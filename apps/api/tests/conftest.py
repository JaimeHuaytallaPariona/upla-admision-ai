"""Configuración global de tests — pytest fixtures compartidas.

Fija APP_ENV=test antes de cualquier import de la app para que los
middlewares (rate_limit, etc.) se comporten de forma determinista
durante los tests. Además inicializa el esquema de la DB SQLite in-memory
para tests que golpean endpoints que requieren persistencia.
"""
import os

# Debe ejecutarse antes de que cualquier módulo de app importe settings
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("LLM_PROVIDER", "claude")
os.environ.setdefault("ANTHROPIC_API_KEY", "dummy-for-tests")

import pytest


@pytest.fixture(scope="session", autouse=True)
def _init_test_db():
    """Crea el esquema SQLite antes de cualquier test.

    El lifespan de FastAPI no se dispara con TestClient(app) directo,
    así que inicializamos el schema manualmente aquí. Para SQLite
    evitamos el CREATE EXTENSION vector (que es específico de PostgreSQL).
    """
    from app.db import engine
    from app.models.db_models import Base as ModelsBase
    # create_all es idempotente y no requiere la extensión vector
    # (los campos Vector se manifiestan como TEXT en SQLite sin pgvector)
    try:
        ModelsBase.metadata.create_all(engine)
    except Exception:
        # Tests que no necesitan DB pueden seguir aunque la creación falle
        pass
    yield


@pytest.fixture(autouse=True)
def _ensure_test_env(monkeypatch):
    """Garantiza APP_ENV=test en cada test, aún si otro test lo cambia."""
    monkeypatch.setenv("APP_ENV", "test")
    try:
        from app.config.settings import get_settings
        get_settings.cache_clear()
    except Exception:
        pass
    yield
