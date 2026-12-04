"""AuthMiddleware — extrae identidad del header Authorization: Bearer.

Comportamiento tolerante:
  - Si el flag eje2.sso.enabled esta OFF -> siempre anonymous (backwards-compat Dia 1)
  - Si no hay header -> anonymous
  - Si token invalido o expirado -> anonymous (no bloquea la request)
  - Si valido -> inyecta Identity en request.state.identity

Expone tambien `x-upla-identity-role` en la respuesta para debugging.
"""
from __future__ import annotations

import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.adapters.base import Identity
from app.adapters.factory import get_auth
from app.config.features import is_enabled

log = logging.getLogger(__name__)


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        # Si SSO esta desactivado, todo pasa como anonymous
        if not is_enabled("eje2.sso.enabled"):
            request.state.identity = Identity.anonymous()
            resp = await call_next(request)
            resp.headers["x-upla-identity-role"] = "anonymous"
            resp.headers["x-upla-sso-enabled"] = "false"
            return resp

        identity = Identity.anonymous()
        auth_header = request.headers.get("authorization", "")

        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()
            if token:
                try:
                    auth = get_auth()
                    verified = auth.verify_token(token)
                    if verified:
                        identity = verified
                    else:
                        log.debug("Token invalido o expirado; se trata como anonymous")
                except Exception as e:
                    log.warning(f"Error verificando token (continuando anonymous): {e}")

        request.state.identity = identity
        resp = await call_next(request)
        resp.headers["x-upla-identity-role"] = identity.role.value
        resp.headers["x-upla-sso-enabled"] = "true"
        return resp
