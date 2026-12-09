"""Rate limiting middleware — Adenda 5 (v0.4).

In-memory rate limiter con token bucket por cliente (IP o user_id).
Para producción multi-replica: swap a Redis-backed (slowapi + Redis).

Configurable via features.yaml:
- eje6.rate_limit.enabled: on/off
- eje6.rate_limit.per_minute: capacidad (default 30 queries/min)
- eje6.rate_limit.burst: tokens iniciales + max bucket (default 10)

Exempt endpoints: /metrics (Prometheus), /health, /auth/login (ya tiene su propio throttle).
"""
from __future__ import annotations

import logging
import time
from collections import defaultdict
from threading import Lock

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config.features import get_flag, is_enabled

log = logging.getLogger(__name__)

# Endpoints excluidos del rate limit
EXEMPT_PATHS = {"/metrics", "/api/v1/health", "/api/v1/auth/login", "/api/v1/auth/refresh"}


class TokenBucket:
    def __init__(self, capacity: int, refill_per_sec: float):
        self.capacity = capacity
        self.tokens = float(capacity)
        self.refill_per_sec = refill_per_sec
        self.last_refill = time.time()

    def try_consume(self, cost: float = 1.0) -> bool:
        now = time.time()
        # Refill
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_sec)
        self.last_refill = now
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self._buckets: dict[str, TokenBucket] = {}
        self._lock = Lock()

    def _client_key(self, request: Request) -> str:
        # Prioridad: user_id del middleware auth > client IP
        identity = getattr(request.state, "identity", None)
        if identity and getattr(identity, "user_id", "anon") != "anon":
            return f"user:{identity.user_id}"
        xff = request.headers.get("x-forwarded-for", "")
        ip = xff.split(",")[0].strip() if xff else (
            request.client.host if request.client else "unknown"
        )
        return f"ip:{ip}"

    async def dispatch(self, request: Request, call_next) -> Response:
        if not is_enabled("eje6.rate_limit.enabled"):
            return await call_next(request)

        # Bypass en entorno de tests para evitar flakiness por acumulación del bucket
        from app.config.settings import get_settings
        if get_settings().app_env == "test":
            return await call_next(request)

        path = request.url.path
        if path in EXEMPT_PATHS or path.startswith("/metrics"):
            return await call_next(request)

        per_minute = int(get_flag("eje6.rate_limit.per_minute", 30) or 30)
        burst = int(get_flag("eje6.rate_limit.burst", 10) or 10)
        refill_per_sec = per_minute / 60.0

        key = self._client_key(request)
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None or bucket.capacity != burst or bucket.refill_per_sec != refill_per_sec:
                bucket = TokenBucket(capacity=burst, refill_per_sec=refill_per_sec)
                self._buckets[key] = bucket
            allowed = bucket.try_consume(1.0)

        if not allowed:
            log.warning(f"Rate limit excedido para {key} en {path}")
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Demasiadas solicitudes. Intenta de nuevo en unos segundos.",
                    "retry_after_seconds": max(1, int(1.0 / refill_per_sec)),
                },
                headers={"Retry-After": str(max(1, int(1.0 / refill_per_sec)))},
            )

        return await call_next(request)
