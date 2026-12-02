"""Endpoints de autenticacion — login/logout/refresh/me.

Todos delegan al AuthAdapter configurado en adapters.yaml (stub por default,
OIDC/Entra/Google/Keycloak cuando se implemente).
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from app.adapters.base import Identity
from app.adapters.factory import get_auth
from app.api.deps import get_current_identity
from app.observability.audit import audit

router = APIRouter(prefix="/auth", tags=["auth"])
log = logging.getLogger(__name__)


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    identity: dict


class IdentityResponse(BaseModel):
    user_id: str
    role: str
    display_name: str
    email: str | None = None
    dni: str | None = None
    is_authenticated: bool


def _identity_to_dict(identity: Identity) -> dict:
    return {
        "user_id": identity.user_id,
        "role": identity.role.value,
        "display_name": identity.display_name,
        "email": identity.email,
        "dni": identity.dni,
        "is_authenticated": identity.is_authenticated,
    }


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, request: Request):
    auth = get_auth()
    result = auth.login(req.username, req.password)
    if result is None:
        log.warning(f"Login fallido para usuario: {req.username}")
        audit.event(
            action="auth.login",
            request=request,
            result="denied",
            extra={"username": req.username},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales invalidas",
        )
    token, identity = result
    log.info(f"Login OK: {identity.display_name} ({identity.role.value})")
    audit.event(
        action="auth.login",
        identity=identity,
        request=request,
        result="ok",
    )
    return TokenResponse(
        access_token=token,
        refresh_token=token,
        identity=_identity_to_dict(identity),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request):
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            try:
                get_auth().logout(token)
            except Exception as e:
                log.warning(f"Error en logout (ignorando): {e}")
    return None


class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/refresh", response_model=TokenResponse)
def refresh(req: RefreshRequest):
    auth = get_auth()
    result = auth.refresh(req.refresh_token)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token invalido o expirado",
        )
    new_access, new_refresh = result
    # Re-verificar para extraer la identidad del nuevo token
    identity = auth.verify_token(new_access)
    if identity is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error renovando identidad",
        )
    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        identity=_identity_to_dict(identity),
    )


@router.get("/me", response_model=IdentityResponse)
def me(identity: Identity = Depends(get_current_identity)):
    return IdentityResponse(**_identity_to_dict(identity))
