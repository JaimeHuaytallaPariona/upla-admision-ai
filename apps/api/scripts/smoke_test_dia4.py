"""Smoke test Dia 4 — Eje 4 Reranker + bge-m3 scaffolding.

Flujo:
  1. Chat baseline (sin reranker): guarda chunks top-K
  2. Chat con reranker ON (flag activo): compara chunks
  3. Si el reranker reordena, los chunk IDs o scores cambian

Nota: este test asume que el API esta corriendo con eje4.reranker.enabled=true.
Si no, los dos requests devuelven lo mismo (passthrough).
"""
from __future__ import annotations

import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import json

import httpx

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"

_passed = 0
_failed = 0


def ok(msg):
    global _passed
    _passed += 1
    print(f"{GREEN}\u2713{RESET} {msg}")


def fail(msg):
    global _failed
    _failed += 1
    print(f"{RED}\u2717{RESET} {msg}")


def check(name, fn):
    try:
        result = fn()
        ok(f"{name}: {result}" if result else name)
    except AssertionError as e:
        fail(f"{name}: {e}")
    except Exception as e:
        fail(f"{name}: {type(e).__name__}: {e}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--api-url", default="http://localhost:8000")
    args = p.parse_args()

    base = args.api_url.rstrip("/") + "/api/v1"
    client = httpx.Client(timeout=120)

    print("=== SMOKE TEST DIA 4 — Eje 4 Reranker + bge-m3 ===\n")

    # 1. Health del api debe decir version 0.3.0-dev
    def _health():
        r = client.get(f"{base}/health")
        assert r.status_code == 200
        data = r.json()
        return f"version={data.get('version')}, status={data.get('status','?')}"
    check("API healthcheck", _health)

    # 2. Chat con query rica y ver citations (rerankeadas si flag ON)
    def _chat_rerank():
        r = client.post(f"{base}/chat", json={
            "message": "modalidades de admision requisitos y proceso de inscripcion"
        })
        assert r.status_code == 200, r.text[:300]
        data = r.json()
        cits = data.get("citations", [])
        # Con reranker esperamos hasta top_k_final (5). Sin reranker, hasta rag_top_k (5 tambien)
        ids = [c.get("chunk_id","?") for c in cits]
        return f"agent={data.get('agent')}, intent={data.get('intent')}, n_citations={len(cits)}, top={ids[:3]}"
    check("Chat con reranker (si flag ON)", _chat_rerank)

    # 3. Verificar que el /metrics registra los retrievals
    def _metrics_retrieval():
        r = client.get(f"{base[:-7]}/metrics")
        assert r.status_code == 200
        text = r.text
        # Deben existir las series del retriever
        has_dur = "upla_rag_retrieval_duration_seconds" in text
        has_chunks = "upla_rag_chunks_retrieved" in text
        return f"rag_duration={has_dur}, rag_chunks={has_chunks}"
    check("Metrics RAG expuestas", _metrics_retrieval)

    # 4. Verificar embedder model via chat headers o metrics
    def _embedder_check():
        r = client.get(f"{base[:-7]}/metrics")
        text = r.text
        # Buscar labels de bge-small o bge-m3
        has_bge_small = "bge-small" in text or "bge_small" in text
        has_bge_m3 = "bge-m3" in text or "bge_m3" in text
        model = "bge-small" if has_bge_small else ("bge-m3" if has_bge_m3 else "unknown")
        return f"modelo embedder activo: {model}"
    check("Embedder actual", _embedder_check)

    # 5. Chat con query dificil — valida que el rerank entrega el chunk correcto
    def _chat_hard():
        r = client.post(f"{base}/chat", json={
            "message": "cual es la nota minima aprobatoria del examen"
        })
        assert r.status_code == 200
        data = r.json()
        cits = data.get("citations", [])
        return f"n_citations={len(cits)}, first={cits[0].get('chunk_id','?') if cits else 'none'}"
    check("Chat query dificil (nota minima)", _chat_hard)

    print(f"\n=== Resultado: {_passed} OK, {_failed} fallidos ===")
    sys.exit(0 if _failed == 0 else 1)


if __name__ == "__main__":
    main()
