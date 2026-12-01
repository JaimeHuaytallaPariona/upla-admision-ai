"""Middleware FastAPI que instrumenta todos los requests con Prometheus.

Uso en app/main.py:
    from app.observability import PrometheusMiddleware, mount_metrics_endpoint

    app = FastAPI(...)
    app.add_middleware(PrometheusMiddleware)
    mount_metrics_endpoint(app)   # expone /metrics
"""
from __future__ import annotations

import re
from time import perf_counter

from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.config.features import is_enabled
from app.observability.metrics import http_duration, http_requests

# Deteccion de paths variables: reemplazamos UUIDs y numeros por :placeholder
# para evitar explosion cardinal de labels Prometheus.
_UUID_RE = re.compile(r"/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_NUM_RE = re.compile(r"/\d+(?=/|$)")


def _normalize_path(path: str) -> str:
    path = _UUID_RE.sub("/:id", path)
    path = _NUM_RE.sub("/:n", path)
    return path


class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not is_enabled("eje6.observability.enabled"):
            return await call_next(request)

        t0 = perf_counter()
        response = await call_next(request)
        elapsed = perf_counter() - t0

        path = request.url.path
        if is_enabled("eje6.observability.include_request_path_in_labels"):
            path = _normalize_path(path)
        else:
            path = "<masked>"

        http_requests.labels(
            method=request.method,
            path=path,
            status=str(response.status_code),
        ).inc()
        http_duration.labels(method=request.method, path=path).observe(elapsed)
        return response


def mount_metrics_endpoint(app: FastAPI, path: str = "/metrics") -> None:
    """Expone el endpoint /metrics en formato Prometheus."""

    @app.get(path, include_in_schema=False)
    def metrics() -> Response:
        if not is_enabled("eje6.observability.expose_metrics_endpoint"):
            return Response(status_code=404)
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
