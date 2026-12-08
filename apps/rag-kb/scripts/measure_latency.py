"""Simulación controlada de latencia y tasa de derivación sobre el stack real.

Corre las 102 queries golden contra el endpoint /chat de la API y mide:
- Latencia p50, p75, p95, p99
- Confidence distribution
- Tasa de derivación simulada (confidence < threshold)
- Breakdown por agente invocado
"""
import time
import statistics
import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import urllib.request, urllib.error

API_BASE = "http://localhost:8000/api/v1"
DERIVATION_THRESHOLD = 0.65  # confidence umbral para derivar a humano

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

def load_golden():
    queries = []
    for p in sorted((ROOT / "data").glob("golden*.jsonl")):
        for line in p.open(encoding="utf-8"):
            if line.strip():
                queries.append(json.loads(line))
    return queries

def call_chat(query, session_id=None):
    body = json.dumps({"message": query, "session_id": session_id}).encode("utf-8")
    req = urllib.request.Request(
        f"{API_BASE}/chat",
        data=body,
        headers={"Content-Type": "application/json"}
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read())
    except (urllib.error.URLError, TimeoutError) as e:
        return None, time.perf_counter() - t0, str(e)
    t1 = time.perf_counter()
    return data, t1 - t0, None

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="limitar a N queries (rapido para prueba)")
    ap.add_argument("--verbose", action="store_true", help="imprimir cada query (no solo cada 10)")
    args = ap.parse_args()

    queries = load_golden()
    if args.limit:
        import random
        random.seed(42)
        # Muestra estratificada por dificultad
        by_diff = {}
        for q in queries:
            by_diff.setdefault(q.get("difficulty", "n/a"), []).append(q)
        sampled = []
        per_bucket = max(1, args.limit // max(1, len(by_diff)))
        for diff, qs in by_diff.items():
            random.shuffle(qs)
            sampled.extend(qs[:per_bucket])
        queries = sampled[:args.limit]

    print(f"Cargadas {len(queries)} queries golden" + (f" (muestra estratificada de --limit={args.limit})" if args.limit else ""))
    print(f"Lanzando contra {API_BASE}/chat...")
    print(f"Umbral de derivacion: confidence < {DERIVATION_THRESHOLD}")
    print()

    results = []
    errors = 0
    for i, q in enumerate(queries, 1):
        text = q.get("query") or q.get("pregunta") or ""
        if not text:
            continue
        data, latency, err = call_chat(text)
        if err:
            errors += 1
            print(f"[{i:3d}/{len(queries)}] ERROR: {err[:60]}")
            continue
        conf = (data or {}).get("confidence", 0.0)
        agent = (data or {}).get("agent", "?")
        results.append({
            "query_id": q.get("query_id", f"q{i}"),
            "difficulty": q.get("difficulty", "n/a"),
            "latency_s": latency,
            "confidence": conf,
            "agent": agent,
            "derived": conf < DERIVATION_THRESHOLD,
        })
        if args.verbose or i % 5 == 0 or i == len(queries):
            print(f"[{i:3d}/{len(queries)}] latency={latency*1000:.0f}ms conf={conf:.2f} agent={agent}")

    if not results:
        print("No hay resultados. Verifica que la API este viva.")
        return

    # Agregados
    lats = sorted([r["latency_s"] for r in results])
    def pct(xs, p): return xs[int(len(xs) * p / 100)]

    print()
    print("=" * 72)
    print("RESULTADOS DE LA SIMULACION")
    print("=" * 72)
    print(f"Queries ejecutadas con exito: {len(results)}/{len(queries)}")
    print(f"Errores: {errors}")
    print()
    print("LATENCIA (ms):")
    print(f"  media:   {statistics.mean(lats)*1000:.0f}")
    print(f"  p50:     {pct(lats, 50)*1000:.0f}")
    print(f"  p75:     {pct(lats, 75)*1000:.0f}")
    print(f"  p95:     {pct(lats, 95)*1000:.0f}")
    print(f"  p99:     {pct(lats, 99)*1000:.0f}")
    print(f"  max:     {max(lats)*1000:.0f}")
    print()
    print("CONFIDENCE:")
    confs = [r["confidence"] for r in results]
    print(f"  media:   {statistics.mean(confs):.2f}")
    print(f"  mediana: {statistics.median(confs):.2f}")
    print(f"  stdev:   {statistics.stdev(confs):.2f}")
    print()
    print("DERIVACION (confidence < {:.2f}):".format(DERIVATION_THRESHOLD))
    derived = sum(1 for r in results if r["derived"])
    print(f"  derivados: {derived} de {len(results)} ({derived/len(results)*100:.1f}%)")
    print()
    print("AGENTES INVOCADOS:")
    agents = {}
    for r in results:
        agents[r["agent"]] = agents.get(r["agent"], 0) + 1
    for a, c in sorted(agents.items(), key=lambda x: -x[1]):
        print(f"  {a:20s} {c:3d} ({c/len(results)*100:.1f}%)")
    print()
    print("POR DIFICULTAD:")
    for diff in ("easy", "medium", "hard"):
        sub = [r for r in results if r["difficulty"] == diff]
        if sub:
            m = statistics.mean([r["latency_s"] for r in sub]) * 1000
            d = sum(1 for r in sub if r["derived"])
            print(f"  {diff:7s} n={len(sub):3d}  latencia_media={m:.0f}ms  derivacion={d/len(sub)*100:.1f}%")

    # Guardar JSONL
    out = ROOT / "reports" / "simulation_latency.jsonl"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print()
    print(f"Detalle guardado en {out}")

if __name__ == "__main__":
    main()
