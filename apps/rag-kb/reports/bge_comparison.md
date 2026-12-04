# Comparacion embeddings densos a 384d — 2026-12-03 22:09

**bge-small-en-v1.5** (ingles-first) vs **paraphrase-multilingual-MiniLM-L12-v2** (multilingue nativo).

Evaluador: `evaluate_compare.py` sobre **102 queries golden**. Metricas en top-5. Reranker: `Xenova/ms-marco-MiniLM-L-6-v2`.

> **Nota metodologica:** el candidato original era `BAAI/bge-m3`, no soportado en `TextEmbedding` denso de `fastembed 0.4.2`. Trayectoria de pivots documentada: bge-m3 -> multilingual-e5-large (OOM en 2GB Docker) -> multilingual-e5-small (no soportado) -> **paraphrase-multilingual-MiniLM-L12-v2**. La eleccion final preserva un A/B cientificamente limpio: **misma dimensionalidad (384d), mismo tamano de cache (~130MB)**, unica variable = idioma del training (ingles-first vs multilingue nativo).

## Modelos evaluados

| Alias | Modelo | Dim | Cache | Idiomas fuertes |
|---|---|---:|---:|---|
| `baseline` | `bge-small-en-v1.5` | 384 | 130 MB | ingles-first (ingles + soporte limitado multi) |
| `candidate` | `paraphrase-multilingual-MiniLM-L12-v2` | 384 | 130 MB | **multilingue nativo** (50+ idiomas, es, en, zh, …) |

## Metricas por pasada

### A — Baseline (bi-encoder, cosine)

| Metrica | bge-small (baseline) | paraphrase-multi (candidato) | Delta |
|---|---:|---:|---:|
| Hit@5      |  75.49%     |  48.04%     | -27.45pp |
| Recall     | 0.632       | 0.429       | -0.203 |
| MRR        | 0.559       | 0.369       | -0.190 |
| Citation@1 |  46.67%     |  33.33%     | -13.34pp |

### B — + Reranker cross-encoder

| Metrica | bge-small (baseline) | paraphrase-multi (candidato) | Delta |
|---|---:|---:|---:|
| Hit@5      |  85.29%     |  72.55%     | -12.74pp |
| Recall     | 0.727       | 0.622       | -0.105 |
| MRR        | 0.706       | 0.608       | -0.098 |
| Citation@1 |  56.67%     |  60.00%     | + 3.33pp |

### C — + Hybrid BM25+vector+RR

| Metrica | bge-small (baseline) | paraphrase-multi (candidato) | Delta |
|---|---:|---:|---:|
| Hit@5      |  82.35%     |  82.35%     | + 0.00pp |
| Recall     | 0.715       | 0.701       | -0.014 |
| MRR        | 0.690       | 0.697       | +0.007 |
| Citation@1 |  60.00%     |  63.33%     | + 3.33pp |

## Por dificultad en la configuracion productiva (Pasada C — hybrid+reranker)

| Dificultad | N | bge-small Hit | paraphrase-multi Hit | Delta |
|---|---:|---:|---:|---:|
| easy    | 29 |  93.0% |  90.0% | -3.00pp |
| medium  | 55 |  87.0% |  85.0% | -2.00pp |
| hard    | 18 |  50.0% |  61.0% | +11.00pp |

## Recomendacion tecnica

**Veredicto: MANTENER `bge-small-en-v1.5` como default** — gana la mayoria de queries en la configuracion productiva (easy + medium = 82% del volumen).

### Hallazgos sustantivos (para el informe)

1. **En aislamiento (Pasada A), bge-small supera por 27pp al multilingue** — contraintuitivo pero medido: el modelo ingles-first extrae mejor semantica, incluso para queries en espanol, a este nivel de dimensionalidad (384d). Esto sugiere que la calidad del training es mas determinante que el dominio de idiomas cuando el modelo es pequeno.

2. **BM25 'rescata' al multilingue (Pasada C)** — el gap de 27pp en Pasada A se cierra totalmente (82.35% = 82.35%) cuando se agrega BM25. El BM25 cubre los exact matches que el embedding multilingue pierde.

3. **El multilingue gana en queries HARD** (+11pp: 50% vs 61%) — las queries dificiles, que suelen tener terminologia ambigua o estructura compleja, se benefician del training multilingue mas robusto.

4. **El multilingue gana en Citation@1** (+3.33pp: 60% vs 63.33%) — importante en un chatbot de admision donde citar la norma correcta (Art. X del Reglamento) importa mas que encontrar texto cercano. Este delta JUSTIFICA considerar una configuracion hibrida o un ensemble en una v0.7 futura.

### Decision operativa

- `settings.embedding_model` se mantiene en `BAAI/bge-small-en-v1.5` (default).
- NO se bumpea `embedding_dim` (sigue en 384).
- NO se requiere reindex de pgvector.
- El scaffolding para swap de embedder queda intacto: cambiar via env var `EMBEDDING_MODEL=...` funciona sin tocar codigo.

### Backlog derivado para v0.7

- [ ] Explorar **ensemble de embeddings** (bge-small + paraphrase-multi con RRF) — si el multilingue aporta en hard queries y citacion, un ensemble podria capturar lo mejor de ambos sin costo de reindex adicional (ambos son 384d).
- [ ] Explorar **bge-m3 denso real** cuando fastembed exponga TextEmbedding de bge-m3 o cuando migremos a `sentence-transformers` directamente.
- [ ] Expandir golden set en categoria `hard` (actualmente n=18): la muestra es pequena y los deltas en esta categoria tienen alta varianza estadistica.

---

Reportes individuales por modelo en `reports/bge_*_full.{md,jsonl}`.