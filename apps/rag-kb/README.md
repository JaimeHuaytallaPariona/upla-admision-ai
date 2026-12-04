# Base de Conocimiento RAG — Sistema Conversacional de Admisión UPLA

Carga inicial y evolución del índice RAG para el asistente conversacional del proceso de admisión UPLA.
**Versión 2.0 · actualizado 2 de diciembre de 2026.**

## Contenido

```
rag-kb/
├── README.md                          ← este archivo
├── schema/
│   └── chunks_schema.json             Esquema JSON-Schema de los chunks
├── data/
│   ├── reglamento_chunks.jsonl        69 chunks del Reglamento 311-2025-CU-UPLA
│   ├── modalidades.jsonl              13 modalidades estructuradas
│   ├── canales.jsonl                  5 canales con ponderación de examen
│   ├── fichas_sgc.jsonl               104 chunks de 14 fichas SGC-FC-PADM v02
│   ├── indicadores_sgc.jsonl          36 indicadores SGC-IND-PADM v02
│   ├── riesgos_amfe.jsonl             18 riesgos AMFE SGC-GDR-PADM-01 v02
│   ├── golden_eval.jsonl              30 consultas golden iniciales (Reglamento)
│   └── golden_sgc.jsonl               72 consultas golden adicionales (SGC)
├── scripts/
│   ├── evaluate.py                    Evaluación básica del recall
│   ├── evaluate_ci.py                 Evaluador usado por CI (umbrales enforced)
│   └── evaluate_compare.py            Evaluador comparativo (baseline/+reranker/+hybrid)
└── docs/
    └── Diseno_RAG_Carga_Inicial.docx  Documento de diseño (18 páginas)
```

**Total indexado**: **245 chunks** (vs 87 en v0.1 → crecimiento 2.8×).
**Golden set**: **102 queries** (30 Reglamento + 72 SGC).

## Fuentes

- **Reglamento General de Admisión de Pregrado UPLA** — Resolución de Consejo Universitario N.° 311-2025-CU-UPLA, aprobada el 28/02/2025, vigencia desde 03/03/2025. 16 páginas, 50 artículos + 6 disposiciones complementarias.
- **Fichas SGC v02** (10/11/2026) — 14 Fichas de Caracterización de Proceso (SGC-FC-PADM), 36 Fichas de Indicador de Desempeño (SGC-IND-PADM) y 18 riesgos de la Matriz AMFE de Gestión de Riesgos (SGC-GDR-PADM-01). Incorporadas al RAG en v0.2.0.

## Puesta en marcha

El RAG se **bootstrapea automáticamente** cuando arranca la API: `apps/api/app/rag/store.py` lee los JSONL de este paquete, calcula embeddings localmente con `fastembed` y los persiste en pgvector. No se requieren claves de servicios externos.

### Entorno local (solo para evaluación independiente)

```bash
# Dependencias mínimas
pip install fastembed numpy jsonschema

# (Postgres solo si se quiere probar con el store completo; el evaluador
# funciona in-memory sin DB)
```

### Validar los JSONL contra el schema

```bash
python -c "
import json, jsonschema
from pathlib import Path
schema = json.loads(Path('schema/chunks_schema.json').read_text())
v = jsonschema.Draft7Validator(schema)
errs = 0
for p in sorted(Path('data').glob('*.jsonl')):
    if 'golden' in p.name: continue
    for i, l in enumerate(p.open(), 1):
        if not l.strip(): continue
        c = json.loads(l)
        for e in v.iter_errors(c):
            errs += 1
            print(f'{p.name}:{i} — {e.message}')
print(f'Errores: {errs}')
"
```

### Evaluación

```bash
# Básica (una sola configuración)
python scripts/evaluate_ci.py --k 5 --strict

# Comparativa (baseline / +reranker / +hybrid+reranker)
python scripts/evaluate_compare.py --k 5
```

### Umbrales enforced en CI

| Métrica | Umbral | Resultado medido v0.4 |
|---|---:|---:|
| Hit rate (@ k=5) | ≥ 85 % | **85.29%** con reranker |
| Recall promedio | ≥ 0.70 | ✓ |
| MRR | ≥ 0.65 | **0.706** con reranker |
| Citación correcta en top-1 | ≥ 70 % | **60%** con hybrid search |

> La evaluación de CI es **in-memory** (no levanta Postgres). Tiempo estimado por
> ejecución: ~30-45 s en un runner estándar de GitHub Actions. El cache de
> fastembed queda guardado entre ejecuciones.

## Política de versionado

El índice se versiona por `version` en cada chunk. Un cambio en el Reglamento
(nueva resolución) o en una ficha SGC genera un ciclo completo de reindexación:
todos los chunks afectados suben `version` y vuelven a embedding. El sistema de
producción mantiene los índices anterior y nuevo en paralelo durante 72 horas
para compatibilidad.

Nunca se mezclan chunks de dos versiones distintas en el mismo índice sin
estrategia de deprecación explícita.

## Sensibilidad de los chunks

| sensitivity | Qué contiene | Quién lo ve |
|---|---|---|
| `public` | Reglamento, modalidades, canales, resumen de procesos SGC, indicadores | Anónimos y autenticados |
| `authenticated_only` | Fichas AMFE completas, riesgos operativos, acciones de mitigación | Staff y admin autenticados |

El retriever aplica `sensitivity_max` a partir del rol en la sesión (ver `app/rag/sensitivity.py`).

## Gobernanza

| Rol | Responsabilidad |
|---|---|
| Jefe de Oficina de Admisión | Aprobación del contenido (dueño del proceso A01-04) |
| Equipo del proyecto | Mantenimiento técnico del índice y del pipeline |
| Oficina de Gestión de la Calidad | Control documental de versiones |
| TI UPLA | Operación del vector store en producción |

## Ciclo de vida

1. **Edición** — se edita el chunk en el JSONL correspondiente (nunca en el vector store).
2. **Commit** — cambio en Git con mensaje referido al artículo, ficha o indicador fuente.
3. **Re-embedding** — el bootstrap de la API detecta el cambio por `content_hash` y re-indexa solo los chunks modificados.
4. **Evaluación** — `scripts/evaluate_ci.py` verifica que no se degradan las métricas (enforced en CI por el workflow `.github/workflows/rag-eval.yml`).
5. **Aprobación** — pull request revisado por el dueño del proceso antes de merge a `main`.
6. **Despliegue** — pipeline CI/CD aplica a producción.
