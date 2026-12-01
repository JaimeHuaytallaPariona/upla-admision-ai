"""RequestIdMiddleware — inyecta X-Request-Id en cada request.

Si el cliente ya envía X-Request-Id, lo propaga. Si no, genera uno.
El id queda disponible en:
  - request.state.request_id
  - respuesta: header X-Request-Id
  - logs: via contextvar + filter opcional

Útil para correlacionar logs, métricas y traces distribuidos.
"""
from __future__ import annotations

import logging
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

log = logging.getLogger(__name__)

_HEADER = "X-Request-Id"


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        rid = request.headers.get(_HEADER) or f"req-{uuid.uuid4().hex[:12]}"
        request.state.request_id = rid
        try:
            resp = await call_next(request)
        except Exception:
            log.exception(f"request failed [rid={rid}]")
            raise
        resp.headers[_HEADER] = rid
        return resp
