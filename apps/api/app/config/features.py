"""Sistema de feature flags — YAML por defecto + override por env vars.

Uso programatico:
    from app.config import is_enabled, feature_flag

    if is_enabled("eje2.sso.enabled"):
        ...

    @feature_flag("eje3.whatsapp.webhook.enabled")
    def webhook_endpoint(...):
        ...

Override por env var: `FLAG_EJE2_SSO_ENABLED=true` sobreescribe el YAML.
Esto permite habilitar/deshabilitar flags sin editar archivos ni redeployar.
"""
from __future__ import annotations

import logging
import os
from functools import lru_cache, wraps
from pathlib import Path
from typing import Any, Callable, TypeVar

import yaml
from fastapi import HTTPException, status

log = logging.getLogger(__name__)

_CONFIG_DIR = Path(__file__).resolve().parent
_FEATURES_YAML = _CONFIG_DIR / "features.yaml"
_ADAPTERS_YAML = _CONFIG_DIR / "adapters.yaml"

F = TypeVar("F", bound=Callable[..., Any])


# ============================================================================
# CARGA DE CONFIG
# ============================================================================


@lru_cache(maxsize=1)
def load_features_config() -> dict[str, Any]:
    """Carga features.yaml. Cache en proceso."""
    if not _FEATURES_YAML.exists():
        log.warning("features.yaml no existe en %s, usando dict vacio", _FEATURES_YAML)
        return {}
    with _FEATURES_YAML.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    log.info("features.yaml cargado con %d grupos", len(data))
    return data


@lru_cache(maxsize=1)
def load_adapters_config() -> dict[str, Any]:
    """Carga adapters.yaml. Cache en proceso."""
    if not _ADAPTERS_YAML.exists():
        raise FileNotFoundError(
            f"adapters.yaml no existe en {_ADAPTERS_YAML}. "
            f"Este archivo es REQUERIDO para que el factory sepa que implementacion "
            f"inyectar en cada adapter."
        )
    with _ADAPTERS_YAML.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    required = {"auth", "messaging", "ocr", "payment", "datasource"}
    missing = required - data.keys()
    if missing:
        raise ValueError(f"adapters.yaml incompleto; faltan: {missing}")
    log.info("adapters.yaml cargado")
    return data


# ============================================================================
# FLAG LOOKUP
# ============================================================================


def get_flag(path: str, default: Any = None) -> Any:
    """Devuelve el valor de un flag por su ruta punteada.

    Primero revisa variable de entorno (FLAG_X_Y_Z), luego el YAML, luego default.
    """
    env_key = "FLAG_" + path.upper().replace(".", "_")
    if env_key in os.environ:
        raw = os.environ[env_key].strip().lower()
        if raw in ("true", "1", "yes", "on"):
            return True
        if raw in ("false", "0", "no", "off"):
            return False
        return os.environ[env_key]  # devolver string crudo

    cfg = load_features_config()
    current = cfg
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return default
        current = current[part]
    return current


def is_enabled(path: str) -> bool:
    """Shortcut para flags booleanos. Fail-closed (default False)."""
    return bool(get_flag(path, default=False))


# ============================================================================
# DECORATOR PARA ENDPOINTS FASTAPI
# ============================================================================


def feature_flag(flag_path: str, status_code: int = status.HTTP_404_NOT_FOUND) -> Callable[[F], F]:
    """Decorator que bloquea un endpoint FastAPI si el flag esta apagado.

    Por defecto devuelve 404 para no revelar que el endpoint existe pero
    esta deshabilitado.
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            if not is_enabled(flag_path):
                raise HTTPException(
                    status_code=status_code,
                    detail=f"Feature '{flag_path}' deshabilitada",
                )
            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            if not is_enabled(flag_path):
                raise HTTPException(
                    status_code=status_code,
                    detail=f"Feature '{flag_path}' deshabilitada",
                )
            return func(*args, **kwargs)

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore[return-value]
        return sync_wrapper  # type: ignore[return-value]

    return decorator


def reset_cache() -> None:
    """Limpia caches de config. Util en tests y cuando se modifica YAML en vivo."""
    load_features_config.cache_clear()
    load_adapters_config.cache_clear()
