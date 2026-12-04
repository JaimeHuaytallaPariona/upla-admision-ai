"""Evaluador comparativo: baseline semantic vs. reranker cross-encoder.

Corre TRES pasadas sobre el mismo golden set y genera un reporte comparativo:
  A) Baseline: top-K por similitud coseno (bi-encoder bge-small-en-v1.5)
  B) Reranker: top-20 por coseno, luego rerank con cross-encoder al top-K
  C) Hybrid+Reranker: fusiona top-20 vector con top-20 BM25 via RRF, luego rerank

Metricas: Hit rate @K, Recall promedio, MRR, Citation match top-1.

Uso:
    python apps/rag-kb/scripts/evaluate_compare.py --k 5 --retrieve-k 20
    python apps/rag-kb/scripts/evaluate_compare.py --markdown reports/rag_compare.md

Dependencias:
    pip install fastembed numpy
"""
from __future__ import annotations

import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse, json, logging, os, statistics
from pathlib import Path
import numpy as np
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'api'))
from app.rag.bm25 import BM25Index

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("rag-compare")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA_DIR = ROOT / "data"

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2")


def load_jsonl(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def normalize_for_embedding(chunk: dict) -> str:
    parts = []
    if chunk.get("chapter"):
        parts.append(f"[Capítulo: {chunk['chapter']}]")
    if chunk.get("article"):
        parts.append(f"[Artículo: {chunk['article']}]")
    if chunk.get("topic"):
        parts.append(f"[Tema: {chunk['topic']}]")
    parts.append(chunk.get("text", ""))
    return " ".join(parts)


def evaluate_pass(queries, chunks, retrieved_indices_per_query, k, label):
    """Calcula Hit, Recall, MRR, Citation para una serie de retrievals."""
    results = []
    for q, retrieved_idxs in zip(queries, retrieved_indices_per_query):
        top_k_idxs = retrieved_idxs[:k]
        retrieved_ids = [chunks[i]["id"] for i in top_k_idxs]
        expected = set(q.get("expected_chunks", []))
        hits = [cid for cid in retrieved_ids if cid in expected]
        recall = len(hits) / len(expected) if expected else 0.0
        rr = 0.0
        for i, cid in enumerate(retrieved_ids, 1):
            if cid in expected:
                rr = 1.0 / i
                break
        citation_match = None
        if q.get("citation_required") and len(top_k_idxs) > 0:
            top_citation = chunks[top_k_idxs[0]].get("citation", "") or ""
            citation_match = q["citation_required"] in top_citation
        results.append({
            "query_id": q["query_id"],
            "query": q["query"],
            "difficulty": q.get("difficulty", "n/a"),
            "hit": rr > 0,
            "recall": recall,
            "mrr": rr,
            "citation_match": citation_match,
            "top_ids": retrieved_ids,
        })

    hit_rate = sum(1 for r in results if r["hit"]) / len(results)
    recall_m = statistics.mean(r["recall"] for r in results)
    mrr = statistics.mean(r["mrr"] for r in results)
    cits = [r["citation_match"] for r in results if r["citation_match"] is not None]
    citation_rate = (sum(cits) / len(cits)) if cits else None

    return {
        "label": label,
        "k": k,
        "n_queries": len(results),
        "hit_rate": hit_rate,
        "recall": recall_m,
        "mrr": mrr,
        "citation_rate": citation_rate,
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=5, help="top-K final a reportar")
    parser.add_argument("--retrieve-k", type=int, default=20,
                        help="candidatos a recuperar antes del rerank")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--markdown", type=Path, help="Exportar reporte markdown")
    parser.add_argument("--jsonl", type=Path, help="Exportar resultados detallados JSONL")
    args = parser.parse_args()

    # --- Cargar chunks + queries ---
    chunks = []
    for path in sorted(args.data_dir.glob("*.jsonl")):
        if "golden" in path.name:
            continue
        for c in load_jsonl(path):
            if "id" in c and "text" in c:
                chunks.append(c)
    log.info(f"Chunks: {len(chunks)}")

    queries = []
    for path in sorted(args.data_dir.glob("golden*.jsonl")):
        for q in load_jsonl(path):
            queries.append(q)
    log.info(f"Queries golden: {len(queries)}")

    if not chunks or not queries:
        log.error("No hay chunks o queries.")
        sys.exit(2)

    # --- Pasada A: baseline (semantic puro) ---
    log.info(f"Cargando embedder {EMBEDDING_MODEL}...")
    from fastembed import TextEmbedding
    emb = TextEmbedding(model_name=EMBEDDING_MODEL)

    chunk_texts = [normalize_for_embedding(c) for c in chunks]
    chunk_embs = np.array(list(emb.embed(chunk_texts)), dtype=np.float32)
    norms = np.linalg.norm(chunk_embs, axis=1, keepdims=True)
    chunk_embs = chunk_embs / np.where(norms > 0, norms, 1)

    query_texts = [q["query"] for q in queries]
    query_embs = np.array(list(emb.embed(query_texts)), dtype=np.float32)
    qnorms = np.linalg.norm(query_embs, axis=1, keepdims=True)
    query_embs = query_embs / np.where(qnorms > 0, qnorms, 1)

    scores = query_embs @ chunk_embs.T
    # Para cada query: ordenar índices desc por score, tomar hasta retrieve_k
    baseline_retrieved = [np.argsort(-scores[qi])[: args.retrieve_k].tolist()
                           for qi in range(len(queries))]

    # Baseline usa los primeros K directamente (sin rerank)
    baseline_result = evaluate_pass(queries, chunks, baseline_retrieved, args.k, "Baseline (coseno)")
    log.info(f"Baseline: Hit={baseline_result['hit_rate']:.2%}, MRR={baseline_result['mrr']:.3f}")

    # --- Pasada B: reranker ---
    log.info(f"Cargando reranker {RERANKER_MODEL}...")
    try:
        from fastembed.rerank.cross_encoder import TextCrossEncoder
        reranker = TextCrossEncoder(model_name=RERANKER_MODEL)
    except Exception as e:
        log.error(f"No se pudo cargar reranker: {e}")
        reranker = None

    reranked_retrieved = []
    if reranker is not None:
        log.info(f"Reranqueando {len(queries)} queries...")
        for qi, q in enumerate(queries):
            cand_idxs = baseline_retrieved[qi]
            cand_texts = [chunks[i]["text"] for i in cand_idxs]
            try:
                rerank_scores = list(reranker.rerank(q["query"], cand_texts))
                # Reordenar índices por rerank_score desc
                paired = sorted(zip(cand_idxs, rerank_scores), key=lambda x: x[1], reverse=True)
                reranked_retrieved.append([p[0] for p in paired])
            except Exception as e:
                log.warning(f"Rerank falló para query {q['query_id']}: {e}")
                reranked_retrieved.append(cand_idxs)
        reranker_result = evaluate_pass(queries, chunks, reranked_retrieved, args.k, "Reranker (cross-encoder)")
        log.info(f"Reranker: Hit={reranker_result['hit_rate']:.2%}, MRR={reranker_result['mrr']:.3f}")
    else:
        reranker_result = None
        log.warning("Reranker no disponible — solo se reporta baseline.")

    # --- Pasada C: hybrid (vector + BM25 RRF) + reranker ---
    log.info("Construyendo índice BM25 para pasada C (hybrid)...")
    bm25 = BM25Index()
    bm25_docs = [{"id": c["id"], "text": c.get("text", ""), "citation": c.get("citation", ""), "metadata": c} for c in chunks]
    bm25.fit(bm25_docs)

    hybrid_retrieved = []
    chunk_id_to_idx = {c["id"]: i for i, c in enumerate(chunks)}
    for qi, q in enumerate(queries):
        # Vector top-20
        vector_idxs = baseline_retrieved[qi][: args.retrieve_k]
        # BM25 top-20
        bm25_top = bm25.search(q["query"], top_k=args.retrieve_k)
        bm25_idxs = [chunk_id_to_idx[doc_id] for doc_id, _ in bm25_top if doc_id in chunk_id_to_idx]

        # RRF merge
        k_rrf = 60
        rrf: dict = {}
        for rank, idx in enumerate(vector_idxs, start=1):
            rrf[idx] = rrf.get(idx, 0.0) + 1.0 / (k_rrf + rank)
        for rank, idx in enumerate(bm25_idxs, start=1):
            rrf[idx] = rrf.get(idx, 0.0) + 1.0 / (k_rrf + rank)
        # Ordenar por RRF score
        merged_idxs = sorted(rrf.items(), key=lambda x: x[1], reverse=True)
        top_idxs = [idx for idx, _ in merged_idxs[: args.retrieve_k]]
        hybrid_retrieved.append(top_idxs)

    # Rerankear los hybrids
    hybrid_reranked_retrieved = []
    if reranker is not None:
        log.info(f"Reranqueando {len(queries)} queries (modo hybrid)...")
        for qi, q in enumerate(queries):
            cand_idxs = hybrid_retrieved[qi]
            cand_texts = [chunks[i]["text"] for i in cand_idxs]
            try:
                rerank_scores = list(reranker.rerank(q["query"], cand_texts))
                paired = sorted(zip(cand_idxs, rerank_scores), key=lambda x: x[1], reverse=True)
                hybrid_reranked_retrieved.append([p[0] for p in paired])
            except Exception as e:
                log.warning(f"Rerank falló en pasada hybrid para query {q['query_id']}: {e}")
                hybrid_reranked_retrieved.append(cand_idxs)
        hybrid_result = evaluate_pass(queries, chunks, hybrid_reranked_retrieved, args.k, "Hybrid+Reranker")
        log.info(f"Hybrid+Reranker: Hit={hybrid_result['hit_rate']:.2%}, MRR={hybrid_result['mrr']:.3f}")
    else:
        hybrid_result = evaluate_pass(queries, chunks, hybrid_retrieved, args.k, "Hybrid (no reranker)")
        log.info(f"Hybrid (no reranker): Hit={hybrid_result['hit_rate']:.2%}")

    # --- Reporte ---
    print("\n" + "=" * 72)
    print(f"EVALUACION COMPARATIVA — baseline vs. reranker")
    print(f"Embedder: {EMBEDDING_MODEL}")
    if reranker_result:
        print(f"Reranker: {RERANKER_MODEL}")
    print(f"Chunks: {len(chunks)}  |  Queries: {len(queries)}  |  k={args.k}  retrieve_k={args.retrieve_k}")
    print("=" * 72)
    print(f"{'Métrica':<18} {'Baseline':>10} {'+Reranker':>12} {'+Hybrid+RR':>12} {'Δ (vs Base)':>14}")
    print("-" * 70)
    def fmt(v, pct=False):
        if v is None: return "N/A"
        return f"{v:.2%}" if pct else f"{v:.3f}"
    def delta(a, b, pct=False):
        if a is None or b is None: return "—"
        d = b - a
        return f"{d*100:+.2f}pp" if pct else f"{d:+.3f}"

    for metric, pct in [("hit_rate", True), ("recall", False), ("mrr", False), ("citation_rate", True)]:
        a = baseline_result.get(metric)
        b = reranker_result.get(metric) if reranker_result else None
        c = hybrid_result.get(metric) if hybrid_result else None
        print(f"{metric:<18} {fmt(a, pct):>10} {fmt(b, pct):>12} {fmt(c, pct):>12} {delta(a, c, pct):>14}")

    print("=" * 72)
    # Por dificultad
    if reranker_result:
        print("\nPor dificultad (Baseline / +Reranker / +Hybrid+RR):")
        for diff in ("easy", "medium", "hard"):
            b_sub = [r for r in baseline_result["results"] if r["difficulty"] == diff]
            r_sub = [r for r in reranker_result["results"] if r["difficulty"] == diff]
            h_sub = [r for r in hybrid_result["results"] if r["difficulty"] == diff]
            if b_sub:
                bh = sum(1 for r in b_sub if r["hit"]) / len(b_sub)
                rh = sum(1 for r in r_sub if r["hit"]) / len(r_sub)
                hh = sum(1 for r in h_sub if r["hit"]) / len(h_sub)
                print(f"  {diff:7}  n={len(b_sub):3}  {bh:.0%} -> {rh:.0%} -> {hh:.0%}  (Δ vs base: {hh-bh:+.0%})")

    # --- Export markdown ---
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        md = []
        md.append("# Evaluación RAG: Baseline vs. Reranker\n")
        md.append(f"**Embedder:** `{EMBEDDING_MODEL}`  ·  **Reranker:** `{RERANKER_MODEL}`\n")
        md.append(f"**Chunks:** {len(chunks)}  ·  **Queries golden:** {len(queries)}  ·  **k:** {args.k}  ·  **retrieve_k:** {args.retrieve_k}\n")
        md.append("\n## Comparativa\n")
        md.append("| Métrica | Baseline (coseno) | Reranker (cross-encoder) | Δ |")
        md.append("|---|---:|---:|---:|")
        for metric, pct in [("hit_rate", True), ("recall", False), ("mrr", False), ("citation_rate", True)]:
            a = baseline_result.get(metric)
            b = reranker_result.get(metric) if reranker_result else None
            md.append(f"| {metric} | {fmt(a, pct)} | {fmt(b, pct)} | {delta(a, b, pct)} |")
        if reranker_result:
            md.append("\n## Por dificultad\n")
            md.append("| Dificultad | N | Baseline Hit | Reranker Hit | Δ |")
            md.append("|---|---:|---:|---:|---:|")
            for diff in ("easy", "medium", "hard"):
                b_sub = [r for r in baseline_result["results"] if r["difficulty"] == diff]
                r_sub = [r for r in reranker_result["results"] if r["difficulty"] == diff]
                if b_sub:
                    bh = sum(1 for r in b_sub if r["hit"]) / len(b_sub)
                    rh = sum(1 for r in r_sub if r["hit"]) / len(r_sub)
                    md.append(f"| {diff} | {len(b_sub)} | {bh:.0%} | {rh:.0%} | {rh-bh:+.0%} |")
        # Queries que mejoraron / empeoraron con reranker
        if reranker_result:
            improved = []
            regressed = []
            for b, r in zip(baseline_result["results"], reranker_result["results"]):
                if not b["hit"] and r["hit"]:
                    improved.append((r["query_id"], r["query"], r["difficulty"]))
                elif b["hit"] and not r["hit"]:
                    regressed.append((r["query_id"], r["query"], r["difficulty"]))
            md.append(f"\n## Queries que MEJORARON con reranker ({len(improved)})\n")
            for qid, q, d in improved[:20]:
                md.append(f"- `{qid}` [{d}] — {q}")
            md.append(f"\n## Queries que EMPEORARON con reranker ({len(regressed)})\n")
            for qid, q, d in regressed[:20]:
                md.append(f"- `{qid}` [{d}] — {q}")
        args.markdown.write_text("\n".join(md), encoding="utf-8")
        log.info(f"Reporte markdown exportado a {args.markdown}")

    # --- Export JSONL (detalle) ---
    if args.jsonl:
        args.jsonl.parent.mkdir(parents=True, exist_ok=True)
        with args.jsonl.open("w", encoding="utf-8") as f:
            f.write(json.dumps({"label": "baseline", "metrics": {k: v for k, v in baseline_result.items() if k != "results"}}) + "\n")
            if reranker_result:
                f.write(json.dumps({"label": "reranker", "metrics": {k: v for k, v in reranker_result.items() if k != "results"}}) + "\n")
            if hybrid_result:
                hybrid_label = "hybrid+reranker" if reranker_result else "hybrid"
                f.write(json.dumps({"label": hybrid_label, "metrics": {k: v for k, v in hybrid_result.items() if k != "results"}}) + "\n")
            for br, rr in zip(baseline_result["results"], reranker_result["results"] if reranker_result else baseline_result["results"]):
                f.write(json.dumps({
                    "query_id": br["query_id"],
                    "query": br["query"],
                    "difficulty": br["difficulty"],
                    "baseline_hit": br["hit"],
                    "baseline_mrr": br["mrr"],
                    "baseline_top": br["top_ids"],
                    "reranker_hit": rr["hit"] if reranker_result else None,
                    "reranker_mrr": rr["mrr"] if reranker_result else None,
                    "reranker_top": rr["top_ids"] if reranker_result else None,
                }) + "\n")
        log.info(f"Resultados detallados exportados a {args.jsonl}")

    sys.exit(0)


if __name__ == "__main__":
    main()
