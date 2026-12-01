"""Embeddings locales via fastembed (ONNX, sin PyTorch).

Modelos soportados (seleccion via flag + env):
  - BAAI/bge-small-en-v1.5  (default — 384d, anglosajón, 50MB)
  - BAAI/bge-m3             (multilingual — 1024d, 500MB, ideal para ES)

Para activar bge-m3:
  1. Flip eje4.multilingual_embedder.enabled = true  (features.yaml)
  2. Setear EMBEDDING_MODEL=BAAI/bge-m3 y EMBEDDING_DIM=1024 en .env
  3. Re-ingestar el corpus (el embedding dim cambia: 384 -> 1024)
     Script: python apps/rag-kb/scripts/ingest.py --reset

TODO (follow-up): script de migracion que agregue una segunda columna
`embedding_m3 vector(1024)` al lado del `embedding vector(384)` existente
para evaluar A/B sin reindex completo.
"""
import logging
import os
from functools import lru_cache

from app.config.features import is_enabled

log = logging.getLogger(__name__)


def _resolve_model_name() -> str:
    """Decide que modelo usar basado en flag + env override."""
    env_override = os.getenv("EMBEDDING_MODEL")
    if env_override:
        return env_override
    if is_enabled("eje4.multilingual_embedder.enabled"):
        return "BAAI/bge-m3"
    from app.config import get_settings
    return get_settings().embedding_model  # default BAAI/bge-small-en-v1.5


@lru_cache(maxsize=1)
def _get_model():
    from fastembed import TextEmbedding
    model_name = _resolve_model_name()
    log.info(f"Cargando modelo de embeddings: {model_name}")
    return TextEmbedding(model_name=model_name)


def embed(text: str) -> list[float]:
    model = _get_model()
    return list(next(model.embed([text])))


def embed_batch(texts: list[str]) -> list[list[float]]:
    model = _get_model()
    return [list(e) for e in model.embed(texts)]


def current_model_name() -> str:
    """Util para logs/metrics."""
    return _resolve_model_name()
