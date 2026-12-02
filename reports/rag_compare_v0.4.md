# Evaluación RAG: Baseline vs. Reranker

**Embedder:** `BAAI/bge-small-en-v1.5`  ·  **Reranker:** `Xenova/ms-marco-MiniLM-L-6-v2`

**Chunks:** 227  ·  **Queries golden:** 102  ·  **k:** 5  ·  **retrieve_k:** 20


## Comparativa

| Métrica | Baseline (coseno) | Reranker (cross-encoder) | Δ |
|---|---:|---:|---:|
| hit_rate | 75.49% | 85.29% | +9.80pp |
| recall | 0.632 | 0.727 | +0.095 |
| mrr | 0.559 | 0.706 | +0.146 |
| citation_rate | 46.67% | 56.67% | +10.00pp |

## Por dificultad

| Dificultad | N | Baseline Hit | Reranker Hit | Δ |
|---|---:|---:|---:|---:|
| easy | 29 | 97% | 97% | +0% |
| medium | 55 | 78% | 87% | +9% |
| hard | 18 | 33% | 61% | +28% |

## Queries que MEJORARON con reranker (12)

- `Q003` [easy] — ¿Hasta cuándo puedo modificar mi inscripción?
- `Q013` [medium] — Si estoy en 5to de secundaria, ¿puedo postular ya?
- `Q017` [medium] — Tengo 42 años y quiero estudiar derecho, ¿puedo postular?
- `Q019` [medium] — ¿Qué materias entran en el examen para Ingeniería Industrial?
- `Q020` [medium] — ¿Qué materias entran en el examen para Enfermería?
- `Q038` [medium] — ¿Cuántos indicadores tiene el proceso de monitoreo y evaluación de la admisión?
- `Q056` [hard] — ¿Cuántos procesos tiene documentados la Oficina de Admisión?
- `Q057` [hard] — ¿Qué tipos de procesos existen en la Oficina de Admisión?
- `Q082` [hard] — ¿Cuántos riesgos significativos tiene la Oficina de Admisión?
- `Q085` [hard] — ¿Cuál es la revaloración prevista del riesgo de filtración del banco de preguntas?
- `Q087` [medium] — ¿Cuál es el responsable del riesgo R-M01-02-01?
- `Q098` [hard] — ¿Qué norma técnica rige los documentos SGC de la Oficina de Admisión?

## Queries que EMPEORARON con reranker (2)

- `Q007` [easy] — ¿Cuántas preguntas tiene el examen de admisión?
- `Q086` [medium] — ¿Qué riesgo tiene la gestión documental de la Oficina de Admisión?