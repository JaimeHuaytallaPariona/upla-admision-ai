"""Reranker cross-encoder — Eje 4.

Mejora el retrieval reranqueando los top-K candidatos con un modelo que ve
query+chunk juntos (mas accurate que el bi-encoder que solo mira cosenos).

Flujo tipico:
  1. Retriever SQL devuelve top 20 por similarity coseno
  2. Rerank con cross-encoder reorder y filtra a top 5
  3. Esos 5 van al LLM

Flag: eje4.reranker.enabled
Modelo: BAAI/bge-reranker-v2-m3 (multilingue, cross-encoder, ~560MB)
         override con env RERANKER_MODEL

Tolerante: si el modelo no carga (p.ej. en entorno sin internet), hace
passthrough — retorna los candidates en el mismo orden, truncados a top_k.
"""
from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import Any

from app.config.features import is_enabled, get_flag

log = logging.getLogger(__name__)

_RERANKER_MODEL = os.getenv("RERANKER_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2")
# Nota: fastembed listado — ms-marco-MiniLM-L-6-v2 es mas chico (80MB) y
# multi-dominio, ideal para prototipo. Para calidad superior:
#   RERANKER_MODEL="BAAI/bge-reranker-v2-m3" (560MB, multilingue)


@lru_cache(maxsize=1)
def _get_reranker():
    """Carga el cross-encoder lazy. None si falla."""
    try:
        from fastembed.rerank.cross_encoder import TextCrossEncoder
        log.info(f"Cargando cross-encoder reranker: {_RERANKER_MODEL}")
        return TextCrossEncoder(model_name=_RERANKER_MODEL)
    except Exception as e:
        log.warning(f"No se pudo cargar reranker {_RERANKER_MODEL}: {e}. "
                    f"Usando passthrough (sin rerank).")
        return None


def is_reranker_enabled() -> bool:
    """Alias de conveniencia."""
    return is_enabled("eje4.reranker.enabled")


def rerank(
    query: str,
    candidates: list[dict[str, Any]],
    top_k: int | None = None,
) -> list[dict[str, Any]]:
    """Rerankea los candidates con el cross-encoder.

    Args:
        query: consulta del usuario
        candidates: lista de dicts con al menos 'text' (los del Retriever)
        top_k: cuántos devolver. Si None, usa eje4.reranker.top_k_final (5)

    Returns:
        Lista de candidates ordenada por `rerank_score` descendente, truncada
        a top_k. Cada item mantiene sus campos originales + 'rerank_score'.

    Si el reranker está OFF o el modelo no cargó: hace passthrough (retorna
    candidates[:top_k] sin tocar el orden).
    """
    if top_k is None:
        top_k = int(get_flag("eje4.reranker.top_k_final", 5) or 5)

    if not candidates:
        return []

    # Si está OFF o solo hay 1, no rerankea
    if not is_reranker_enabled() or len(candidates) <= 1:
        return candidates[:top_k]

    model = _get_reranker()
    if model is None:
        log.debug("Reranker no disponible; passthrough")
        return candidates[:top_k]

    try:
        texts = [c.get("text", "") for c in candidates]
        pairs = [(query, t) for t in texts]
        # TextCrossEncoder.rerank devuelve puntajes paralelos a los pairs
        scores = list(model.rerank(query, texts))
        # Anotar + ordenar
        for c, s in zip(candidates, scores):
            c["rerank_score"] = float(s)
        reranked = sorted(candidates, key=lambda c: c["rerank_score"], reverse=True)
        return reranked[:top_k]
    except Exception as e:
        log.warning(f"Error durante rerank (passthrough): {e}")
        return candidates[:top_k]


def warmup() -> bool:
    """Pre-carga el modelo. Util en lifespan startup. Devuelve True si cargó OK."""
    if not is_reranker_enabled():
        return False
    return _get_reranker() is not None
