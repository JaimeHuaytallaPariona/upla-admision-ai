# Changelog

Todos los cambios notables se documentan aquí. El formato sigue
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el versionado
[SemVer](https://semver.org/lang/es/).

## [0.4.1] — 2026-12-08

Patch de identidad visual: alineación estricta con el Manual de Marca UPLA.

### Added
- `docs/REBRANDING-UPLA.md` v2.0 — referencia completa al Manual de Marca (Indecopi Exp. 952962-2022/DSD) con trazabilidad página por página.
- Sección "Los seis principios de la marca UPLA" en el landing (hexágonos numerados con Ciencia, Cambio, Conocimiento, Enseñanza-Aprendizaje, Identidad andina, Respeto).
- Clip-path hexagonal (`.upla-hex`) y patrón hexagonal (`.upla-hex-bg`) reutilizables en Tailwind.
- `apps/rag-kb/scripts/measure_latency.py` — script de simulación controlada de latencia.
- `apps/rag-kb/reports/simulation_latency.jsonl` — resultados de la corrida (n=9 con --limit) que sustentan la Figura 8 del informe final.
- "PERÚ" en el footer conforme convención institucional (manual pág. 32).

### Changed
- Tipografía global: Inter → **Montserrat** (secundaria oficial UPLA).
- Logo horizontal del header: respeto del tamaño mínimo 113px (manual pág. 30).
- Avatares de mensajes: `rounded-full` → clip-path hexagonal (motivo del isotipo).
- Chip "derivar a humano": `bg-upla-accent-light` → outline azul primario.

### Removed
- **Todos los tokens `upla-accent*` (color dorado `#f7b500`)** — prohibidos por el manual (pág. 20).
- Fondo hero dorado reemplazado por paleta pura azul primario + blanco.

### Compliance
- Única paleta activa: Pantone 106-8C (`#0063A8`) y sus variantes de luminosidad + blanco.
- Alcance: solo `apps/web` + `docs/`. Backend sin cambios funcionales.

## [0.4.0] — 2026-12-02

Cinco adendas sobre v0.3.0 para elevar el nivel técnico y perceptivo del sistema.

### Adenda 1 — Evaluación comparativa cuantitativa
- `apps/rag-kb/scripts/evaluate_compare.py`: evaluador con 2-3 pasadas (baseline / +reranker / +hybrid+reranker)
- Reporta Hit@K, Recall, MRR, Citation match + breakdown por dificultad
- Resultados sobre 102 queries golden:
  - Hit@5: 75.49% → **85.29%** con reranker (+9.80pp); +28pp en queries hard
  - Citation@1: 46.67% → 56.67% (+10pp) con reranker, **60%** con hybrid (+13.33pp)
- Exporta markdown + JSONL para auditoría

### Adenda 2 — Streaming SSE del chat
- `app/llm/base.py`: método `complete_stream()` con fallback a `complete()`
- `app/llm/claude.py`: streaming real via Anthropic SDK (`messages.stream`)
- `app/llm/ollama.py`: streaming real via Ollama (`/api/chat` con `stream=true`)
- `app/agents/rag_agent.py`: nuevo `run_stream()` que yields eventos `start/chunk/done`
- `app/api/chat.py`: endpoint `POST /chat/stream` con `StreamingResponse` SSE
- Frontend: `sendChatStream()` con `ReadableStream` + `TextDecoder`; ChatWindow actualiza el mensaje in-place word-by-word
- Impacto UX: primer token visible en ~500ms (vs ~3-5s en blanco)

### Adenda 3 — Memoria conversacional + Clarification agent
- `app/agents/summarizer.py`: summary cacheado en `session.state` cuando historial >10 turnos
- `app/agents/clarification_agent.py`: dispara en queries ambiguas cortas (`informacion`, `ayuda`, etc.)
- `should_clarify()` con doble regla: puramente ambigua O confidence<0.70+corta+sin keywords
- Integración transparente: orchestrator inyecta clarificación antes del dispatch; RAG inyecta summary en el prompt

### Adenda 4 — Hybrid Search (BM25 + vector con RRF)
- `app/rag/bm25.py`: BM25Index pure-Python (sin deps nuevos)
  - Tokenizer español con strip accents + stopwords
  - Indexa text + citation + metadata.article/citation/source_code
  - Captura códigos exactos (Art. 17°, R-M01-02-01, SGC-FC-PADM-01)
- `app/rag/retriever.py`: fusión Reciprocal Rank Fusion (k=60) entre vector y BM25 top-20 antes del rerank
- Finding: hybrid trade-off Hit@5 (-3pp) por Citation@1 (+3.33pp) vs reranker solo — importante en chatbot de admisión donde citar precisamente > encontrar texto cercano

### Adenda 5 — Rate limiting + PII scrubbing + Audit log
- `app/observability/pii_filter.py`: `scrub()` redacta DNI/email/phone/card; `PIIFilter` en root logger; preserva códigos SGC
- `app/observability/audit.py`: `audit.event()` emite JSON a logger dedicado `app.audit` con user_id, role, request_id, client_ip
- `app/middleware/rate_limit.py`: token bucket in-memory thread-safe (per user_id o IP); flags configurables; exempt /metrics /health /auth/login
- Integrado en `/auth/login` y `/admin/config`

### Añadido — Infraestructura
- `features.yaml`: 10+ flags nuevos en eje4/eje6/eje7
- Comando bump de versión a 0.4.0

### Cambios en comportamiento
- Chat endpoint tiene ahora 2 caminos: tradicional (`/chat`) y streaming (`/chat/stream`)
- Queries vagas reciben clarificación en vez de respuesta diluida de RAG
- Conversaciones largas mantienen contexto via summary

## [0.3.0] — 2026-12-01

### Añadido — Eje 2 (SSO + Autorización)
- Pattern swap-ready con 5 interfaces ABC (`AuthAdapter`, `MessagingAdapter`, `OCRAdapter`, `PaymentAdapter`, `DataSourceAdapter`)
- StubAuthAdapter con 3 roles (postulante, staff, admin) + JWT HS256 TTL 8h
- AuthMiddleware tolerante + dependencies `get_current_identity`, `require_role`
- Endpoints `/auth/login`, `/auth/logout`, `/auth/refresh`, `/auth/me`
- Endpoints admin protegidos: `/admin/overview`, `/admin/config`, `/admin/inscripciones-rbac`, `/admin/analytics`
- Módulo `app/rag/sensitivity.py`: fuente única de verdad para mapeo rol → sensitivities permitidas
- Filtro de sensitivity integrado al retriever (fail-closed para roles desconocidos)
- Frontend: `authClient` singleton, `LoginModal`, `UserMenu`, `RoleGuard`, panel `/admin`

### Añadido — Eje 3 (WhatsApp)
- Módulo `app/messaging/` con `WebhookDeduplicator` LRU-TTL thread-safe (10k, 300s)
- `find_or_create_session_for_phone` via `session.state` JSONB
- Webhook completo: HMAC-SHA256 → parse_incoming → dedup → orchestrator → outbound reply
- Stub de MessagingAdapter compatible con Meta Business API v18+
- Swap-ready: cambiar stub → MetaWhatsAppAdapter via `adapters.yaml`

### Añadido — Eje 4 (Reranker + bge-m3 scaffolding)
- Cross-encoder `Xenova/ms-marco-MiniLM-L-6-v2` (80MB, multi-dominio)
- `app/rag/reranker.py` con lazy-load + fallback a passthrough
- Retriever integra rerank post-SQL (top-20 → top-5)
- Embedder scaffolded para bge-m3 (swap documentado)

### Añadido — Eje 5 (OCR DNI)
- Endpoint `POST /api/v1/ocr/dni` con upload multipart
- StubOCRAdapter con 3 perfiles sintéticos pre-cargados
- Límite configurable (10MB default, flag `eje5.ocr.max_image_size_mb`)
- Swap-ready para AWS Textract / Azure Document Intelligence / Google Cloud Vision

### Añadido — Eje 6 (Observability)
- Métricas Prometheus con prefijo `upla_*` (11 series)
- Grafana 11.2.2 con 2 dashboards pre-provisionados (Operational, Agentes & Embudo)
- `RequestIdMiddleware`: correlation ID en cada request (header `X-Request-Id`)
- Alert rules Prometheus: `HighErrorRate5xx`, `HighLatencyP95`, `APIDown`, `HandoffRateHigh`
- Orchestrator instrumentado con intent/agent/handoff counters + duration histograms

### Añadido — Eje 7 (UX + Analytics)
- Endpoint `/admin/analytics` con funnel, canales y top modalidades
- Feature flag darkmode (frontend ready)
- Generadores sintéticos reproducibles (5k postulantes, 3.25k inscripciones, 2.76k pagos/resultados)

### Añadido — Transversal
- Feature flags YAML + override por env (`FLAG_EJE2_SSO_ENABLED=true`)
- Decorador `@feature_flag(...)` para gating granular
- Factory pattern (`adapters.yaml`) para swap sin cambios de código
- Smoke tests cross-stack por Eje (día 1-5)
- Documentación `docs/ARCHITECTURE.md` consolidada

### Cambiado
- Bump versión a `0.3.0`
- Patrón de config: `app/config/` ahora es paquete (settings legacy + features + adapters)
- Retriever acepta `identity` opcional; sensitivity_max derivado centralmente
- Orchestrator acepta `Identity` del AuthMiddleware

### Deprecado
- `app/config.py` legacy (reemplazado por paquete `config/`)

## [0.2.0] — 2026-11-26

### Añadido — Eje 1
- 158 chunks desde documentos SGC reales (14 fichas + 36 indicadores + 18 riesgos AMFE)
- Golden set expandido a 102 queries
- CI workflow `rag-eval.yml` con umbrales enforced
- Fichas AMFE con sensitivity `authenticated_only`

## [0.1.0] — 2026-11-10

### Añadido
- MVP del backend FastAPI + 7 agentes especializados
- RAG con pgvector + fastembed (BAAI/bge-small-en-v1.5)
- Orquestador con intent router heurístico + fallback LLM
- Frontend Next.js 14 con chat + panel legacy
- Dockerización completa (compose con api, web, postgres)

