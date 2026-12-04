# Changelog

Todos los cambios notables se documentan aquí. El formato sigue
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el versionado
[SemVer](https://semver.org/lang/es/).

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
