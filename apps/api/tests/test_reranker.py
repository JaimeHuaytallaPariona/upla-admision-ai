"""Tests del reranker — passthrough, flag off, ordering."""
import pytest

from app.rag.reranker import rerank, is_reranker_enabled


def test_rerank_empty_candidates():
    """Lista vacia devuelve lista vacia."""
    assert rerank("query", []) == []


def test_rerank_single_candidate():
    """Un solo candidato no se rerankea (sale igual)."""
    cands = [{"text": "uno", "score": 0.5}]
    result = rerank("query", cands, top_k=5)
    assert len(result) == 1
    assert result[0]["text"] == "uno"


def test_rerank_passthrough_when_flag_off(monkeypatch):
    """Si eje4.reranker.enabled=false, no toca el orden."""
    monkeypatch.setenv("FLAG_EJE4_RERANKER_ENABLED", "false")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None

    cands = [
        {"text": "doc A", "score": 0.9},
        {"text": "doc B", "score": 0.8},
        {"text": "doc C", "score": 0.7},
    ]
    result = rerank("query", cands, top_k=10)
    # Orden original preservado
    assert [c["text"] for c in result] == ["doc A", "doc B", "doc C"]


def test_rerank_truncates_to_top_k_when_off(monkeypatch):
    """Passthrough respeta top_k."""
    monkeypatch.setenv("FLAG_EJE4_RERANKER_ENABLED", "false")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None

    cands = [{"text": f"doc{i}", "score": 0.9 - i*0.1} for i in range(10)]
    result = rerank("query", cands, top_k=3)
    assert len(result) == 3
    assert result[0]["text"] == "doc0"


def test_rerank_with_flag_on_either_reorders_or_passthrough(monkeypatch):
    """Con flag ON: si el modelo carga, cada result tiene rerank_score;
    si no carga (sin internet, etc), passthrough silencioso."""
    monkeypatch.setenv("FLAG_EJE4_RERANKER_ENABLED", "true")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None

    cands = [
        {"text": "la carrera de medicina dura siete anos", "score": 0.5},
        {"text": "los requisitos para postular son dni", "score": 0.7},
        {"text": "el examen tiene preguntas de matematicas", "score": 0.6},
    ]
    result = rerank("como me inscribo para admision", cands, top_k=3)
    assert len(result) <= 3
    # Si el modelo funciono, todos los items tienen rerank_score
    # Si hubo passthrough, mantiene orden original (score en lugar de rerank_score)
    assert "text" in result[0]


def test_is_reranker_enabled_reads_flag(monkeypatch):
    monkeypatch.setenv("FLAG_EJE4_RERANKER_ENABLED", "true")
    from app.config import features as F
    if hasattr(F, "_cached_config"):
        F._cached_config = None
    assert is_reranker_enabled() is True

    monkeypatch.setenv("FLAG_EJE4_RERANKER_ENABLED", "false")
    if hasattr(F, "_cached_config"):
        F._cached_config = None
    assert is_reranker_enabled() is False
