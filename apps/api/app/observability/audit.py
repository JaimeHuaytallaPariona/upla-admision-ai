"""Audit log — Adenda 5 (v0.4).

Registra accesos a endpoints admin + acciones sensibles en un logger
dedicado con formato JSON. Los eventos se pueden rutear después a ELK/
Splunk/CloudWatch configurando un handler custom del logger 'app.audit'.

Uso:
    from app.observability.audit import audit
    audit.event(action="admin.config.read", identity=identity, request=request)
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from fastapi import Request

from app.adapters.base import Identity

# Logger dedicado — en producción se conecta a un handler JSON a stdout + file
_audit_logger = logging.getLogger("app.audit")
_audit_logger.setLevel(logging.INFO)
_audit_logger.propagate = False  # No propagar al root (evita duplicados)

# Handler default si nadie lo configuró: stream con JSON compacto
if not _audit_logger.handlers:
    h = logging.StreamHandler()
    h.setFormatter(logging.Formatter("AUDIT %(asctime)s %(message)s"))
    _audit_logger.addHandler(h)


class AuditEventBus:
    """Helper para emitir eventos de audit con metadata consistente."""

    def event(
        self,
        action: str,
        identity: Identity | None = None,
        request: Request | None = None,
        result: str = "ok",
        extra: dict[str, Any] | None = None,
    ) -> None:
        """Emite un evento de audit.

        action: slug jerárquico (admin.config.read, auth.login, chat.message, etc.)
        identity: identity del usuario que hizo la acción (si hay)
        request: request de FastAPI para extraer IP, request_id
        result: "ok" | "denied" | "error" | "..."
        extra: campos adicionales (p.ej. {"target_id": "u-123"})
        """
        payload: dict[str, Any] = {
            "ts": datetime.utcnow().isoformat() + "Z",
            "action": action,
            "result": result,
        }
        if identity is not None:
            payload["user_id"] = identity.user_id
            payload["role"] = identity.role.value
        if request is not None:
            payload["request_id"] = getattr(request.state, "request_id", None)
            # Cliente IP — detrás de proxy puede estar en X-Forwarded-For
            xff = request.headers.get("x-forwarded-for", "")
            payload["client_ip"] = xff.split(",")[0].strip() if xff else (
                request.client.host if request.client else None
            )
        if extra:
            payload["extra"] = extra

        try:
            _audit_logger.info(json.dumps(payload, ensure_ascii=False))
        except Exception:
            # Nunca fallar la acción original por un error de audit
            pass


audit = AuditEventBus()
