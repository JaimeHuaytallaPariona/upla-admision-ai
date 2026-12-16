"""Recuperacion hibrida (semantica + filtros categoricos) contra pgvector."""
import logging
from typing import Any

from sqlalchemy import text as sql_text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.config.features import get_flag, is_enabled
from app.rag.bm25 import BM25Index
from app.rag.embedder import embed
from app.rag.reranker import is_reranker_enabled, rerank

log = logging.getLogger(__name__)


class Retriever:
    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        topic: str | None = None,
        modalidad: str | None = None,
        canal: str | None = None,
        sensitivity_max: str = "public",
        source_type: str | None = None,
    ) -> list[dict[str, Any]]:
        # Si el reranker esta ON, recupera top_k_retrieve (20) para rerankear
        # luego a top_k_final. Si esta OFF, pide directamente top_k.
        base_k = top_k or self.settings.rag_top_k
        if is_reranker_enabled():
            top_k = int(get_flag("eje4.reranker.top_k_retrieve", 20) or 20)
        else:
            top_k = base_k
        q_vec = embed(query)

        if sensitivity_max == "public":
            allowed = ["public"]
        elif sensitivity_max == "authenticated_only":
            allowed = ["public", "authenticated_only"]
        else:
            allowed = ["public", "authenticated_only", "internal_only"]

        where = ["((metadata::jsonb)->>'sensitivity') IN :allowed"]
        params: dict[str, Any] = {"q": str(q_vec), "allowed": tuple(allowed), "k": top_k}

        if topic:
            where.append("((metadata::jsonb)->>'topic') = :topic")
            params["topic"] = topic
        if modalidad:
            where.append(
                "((metadata::jsonb)->'modalidades_aplicables' ? :modalidad OR "
                "(metadata::jsonb)->'modalidades_aplicables' ? 'todas')"
            )
            params["modalidad"] = modalidad
        if canal:
            where.append(
                "((metadata::jsonb)->'canales_aplicables' ? :canal OR "
                "(metadata::jsonb)->'canales_aplicables' ? 'todos')"
            )
            params["canal"] = canal
        if source_type:
            where.append("((metadata::jsonb)->>'source_type') = :source_type")
            params["source_type"] = source_type

        where_sql = " AND ".join(where)

        sql = f"""
            SELECT id, text, metadata,
                   1 - (embedding <=> CAST(:q AS vector)) AS score
            FROM kb_chunks
            WHERE {where_sql}
            ORDER BY embedding <=> CAST(:q AS vector)
            LIMIT :k;
        """
        rows = self.db.execute(sql_text(sql), params).fetchall()

        results = [
            {
                "id": r[0],
                "text": r[1],
                "metadata": r[2],
                "score": float(r[3]),
                "citation": (r[2] or {}).get("citation", ""),
            }
            for r in rows
        ]

        # Hybrid Search (Eje 4 Adenda 4) — combina vector con BM25 via RRF
        if is_enabled("eje4.hybrid_search.enabled") and len(results) > 1:
            try:
                bm25_idx = get_bm25_index(self.db)
                bm25_top = bm25_idx.search(query, top_k=len(results))
                # Mapear vector rank
                vector_ranked = [(r["id"], r["score"]) for r in results]
                # RRF
                rrf_scores = _rrf_merge(vector_ranked, bm25_top)
                # Reordenar results por RRF (manteniendo todos los campos originales)
                results_by_id = {r["id"]: r for r in results}
                # Añadir docs de BM25 que no estaban en vector
                for doc_id, _ in bm25_top:
                    if doc_id not in results_by_id:
                        # Recuperar datos del doc desde DB
                        row = self.db.execute(
                            sql_text("SELECT id, text, metadata FROM kb_chunks WHERE id = :id"),
                            {"id": doc_id},
                        ).fetchone()
                        if row:
                            meta = row[2] or {}
                            results_by_id[doc_id] = {
                                "id": row[0],
                                "text": row[1],
                                "metadata": meta,
                                "score": 0.0,  # score vector 0 (no estaba en vector top)
                                "citation": meta.get("citation", ""),
                            }
                # Orden final por RRF score desc
                merged = sorted(
                    results_by_id.values(),
                    key=lambda r: rrf_scores.get(r["id"], 0.0),
                    reverse=True,
                )
                # Anotar rrf_score para debug
                for r in merged:
                    r["rrf_score"] = rrf_scores.get(r["id"], 0.0)
                results = merged
            except Exception as e:
                log.warning(f"Hybrid search falló (fallback a vector solo): {e}")

        # Rerank (Eje 4) — si el flag esta ON y hay mas de 1 candidato
        if is_reranker_enabled() and len(results) > 1:
            k_final = int(get_flag("eje4.reranker.top_k_final", 5) or 5)
            results = rerank(query, results, top_k=k_final)

        return results


def format_context(chunks: list[dict[str, Any]]) -> str:
    if not chunks:
        return "(sin fuentes recuperadas)"
    parts = []
    for i, c in enumerate(chunks, 1):
        cit = c.get("citation", "sin cita")
        parts.append(f"[Fuente {i}] {c['text']}\n-> Citar como: {cit}")
    return "\n\n".join(parts)



# ============================================================
# Hybrid Search — Adenda 4 (v0.4)
# ============================================================

_BM25_INDEX: BM25Index | None = None


def get_bm25_index(db: Session) -> BM25Index:
    """Lazy-load del índice BM25 global. Lee todos los chunks de la DB.

    Se construye una sola vez por proceso. Si se añaden chunks en runtime,
    hay que reiniciar el api (o llamar reset_bm25_index + rebuild).
    """
    global _BM25_INDEX
    if _BM25_INDEX is not None and _BM25_INDEX.is_fitted():
        return _BM25_INDEX

    log.info("Construyendo índice BM25 desde la DB...")
    rows = db.execute(
        sql_text("SELECT id, text, metadata FROM kb_chunks"),
    ).fetchall()
    docs = []
    for r in rows:
        meta = r[2] or {}
        docs.append({
            "id": r[0],
            "text": r[1],
            "metadata": meta,
            "citation": meta.get("citation", ""),
        })
    idx = BM25Index()
    idx.fit(docs)
    _BM25_INDEX = idx
    return idx


def reset_bm25_index() -> None:
    """Fuerza re-construcción del BM25 en la siguiente llamada."""
    global _BM25_INDEX
    _BM25_INDEX = None


def _rrf_merge(
    vector_ranked: list[tuple[str, float]],
    bm25_ranked: list[tuple[str, float]],
    k: int = 60,
) -> dict[str, float]:
    """Reciprocal Rank Fusion. Combina dos rankings en un score agregado.

    RRF(d) = sum over rankings r of (1 / (k + rank_r(d)))

    No requiere normalizar scores. k=60 es el valor estándar.
    Retorna {doc_id: rrf_score}.
    """
    rrf: dict[str, float] = {}
    for rank, (doc_id, _) in enumerate(vector_ranked, start=1):
        rrf[doc_id] = rrf.get(doc_id, 0.0) + 1.0 / (k + rank)
    for rank, (doc_id, _) in enumerate(bm25_ranked, start=1):
        rrf[doc_id] = rrf.get(doc_id, 0.0) + 1.0 / (k + rank)
    return rrf
