"""Stub de AuthAdapter — para desarrollo y demo.

Que simula:
  - 3 usuarios pre-registrados (1 por rol: postulante, staff, admin)
  - Tokens JWT firmados con un secreto fijo (del .env o default)
  - Expiracion configurable (default 8h)

Limitaciones:
  - Usuarios hardcodeados: NO hay registro / gestion de cuentas
  - No hay refresh real: el refresh devuelve un token nuevo con misma expiracion
  - No valida nada contra LDAP / BD de UPLA

Para pasar a produccion: reemplazar por adapter OIDC real (Azure AD, Google
Workspace, Keycloak). La interfaz AuthAdapter queda igual; solo cambia la
implementacion en config/adapters.yaml.
"""
from __future__ import annotations

import logging
import os
from datetime import datetime, timedelta
from typing import Optional

import jwt

from app.adapters.base import AuthAdapter, Identity, Role

log = logging.getLogger(__name__)

_SECRET = os.getenv("AUTH_STUB_SECRET", "dev-only-stub-secret-replace-in-prod")
_TTL_HOURS = int(os.getenv("AUTH_STUB_TTL_HOURS", "8"))
_ALGO = "HS256"

# Usuarios pre-registrados (hardcodeados — es un STUB)
_USERS = {
    "postulante.demo": {
        "password": "postulante123",
        "identity": Identity(
            user_id="u-postulante-demo-001",
            role=Role.POSTULANTE,
            display_name="Ana Maria Perez Quispe (demo)",
            email="ana.perez@test.synthetic.upla.local",
            dni="99000001",
        ),
    },
    "staff.demo": {
        "password": "staff123",
        "identity": Identity(
            user_id="u-staff-demo-001",
            role=Role.STAFF,
            display_name="Personal de Admision (demo)",
            email="staff.demo@test.synthetic.upla.local",
        ),
    },
    "admin.demo": {
        "password": "admin123",
        "identity": Identity(
            user_id="u-admin-demo-001",
            role=Role.ADMIN,
            display_name="Jefe de Admision (demo)",
            email="admin.demo@test.synthetic.upla.local",
        ),
    },
}


class StubAuthAdapter(AuthAdapter):
    def __init__(self, secret: Optional[str] = None, ttl_hours: Optional[int] = None):
        self._secret = secret or _SECRET
        self._ttl = timedelta(hours=ttl_hours or _TTL_HOURS)
        if self._secret == "dev-only-stub-secret-replace-in-prod":
            log.warning(
                "StubAuthAdapter usando secreto por defecto. "
                "Configura AUTH_STUB_SECRET en .env para dev."
            )

    def verify_token(self, token: str) -> Optional[Identity]:
        try:
            payload = jwt.decode(token, self._secret, algorithms=[_ALGO])
        except jwt.ExpiredSignatureError:
            log.info("Token expirado")
            return None
        except jwt.InvalidTokenError as e:
            log.info("Token invalido: %s", e)
            return None

        try:
            return Identity(
                user_id=payload["sub"],
                role=Role(payload["role"]),
                display_name=payload["name"],
                email=payload.get("email"),
                dni=payload.get("dni"),
            )
        except (KeyError, ValueError) as e:
            log.warning("Payload de token malformado: %s", e)
            return None

    def login(self, username: str, password: str) -> Optional[tuple[str, Identity]]:
        user = _USERS.get(username)
        if not user or user["password"] != password:
            log.info("Login fallido para '%s'", username)
            return None

        identity = user["identity"]
        token = self._mint_token(identity)
        log.info("Login OK: %s (%s)", username, identity.role.value)
        return token, identity

    def logout(self, token: str) -> None:
        # JWT stateless: no hay revocation server-side en el stub
        log.info("Logout (no-op en stub JWT)")

    def refresh(self, refresh_token: str) -> Optional[tuple[str, str]]:
        identity = self.verify_token(refresh_token)
        if not identity:
            return None
        new_access = self._mint_token(identity)
        new_refresh = self._mint_token(identity)  # En real: refresh con TTL mayor
        return new_access, new_refresh

    def _mint_token(self, identity: Identity) -> str:
        now = datetime.utcnow()
        payload = {
            "sub": identity.user_id,
            "role": identity.role.value,
            "name": identity.display_name,
            "email": identity.email,
            "dni": identity.dni,
            "iat": now,
            "exp": now + self._ttl,
            "iss": "upla-admision-ai-stub",
        }
        return jwt.encode(payload, self._secret, algorithm=_ALGO)
