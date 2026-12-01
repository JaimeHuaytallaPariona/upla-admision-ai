# Arquitectura — Sistema Multiagente de Admisión UPLA v0.3

**Versión:** v0.3 (en desarrollo) · Día 1 de 5 · fundacional transversal
**Autor:** Msc. Jaime A. Huaytalla Pariona
**Última actualización:** 2026-12-01

Este documento es el **mapa maestro** del sistema. Describe los componentes principales, la estrategia de los 7 Ejes de v0.2, y el contrato **swap-ready** que los habilita a todos.

---

## 1. Visión de 30 segundos

Un asistente conversacional multi-agente para la Oficina de Admisión UPLA. Responde a postulantes (web + WhatsApp) con citas verificables del Reglamento y del SGC. Se conecta — vía adapters desacoplados — a los servicios reales de la Oficina (auth, mensajería, OCR, pagos, CRM) cuando estos estén habilitados institucionalmente.

En v0.3 (este release), los adapters se entregan en modo **stub-ready**: la lógica de negocio y la UI están completas, los contratos están firmados, y el swap a servicios reales es un cambio de configuración, no de código.

---

## 2. Vista de alto nivel

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CANALES DE ENTRADA                           │
│  ┌──────────────┐   ┌───────────────┐   ┌──────────────────────┐    │
│  │   Web chat   │   │   WhatsApp    │   │   Panel administrativo│    │
│  │  (Next.js)   │   │  (webhook)    │   │        (Next.js)      │    │
│  └──────┬───────┘   └───────┬───────┘   └──────────┬───────────┘    │
└─────────┼───────────────────┼──────────────────────┼────────────────┘
          │                   │                      │
          └─────────┬─────────┴──────────────────────┘
                    │
          ┌─────────▼──────────┐
          │   AUTH MIDDLEWARE  │ ← Eje 2 (SSO + roles + sensitivity filter)
          └─────────┬──────────┘
                    │
          ┌─────────▼──────────┐
          │    ORQUESTADOR     │ ← intent_router (heurística + LLM fallback)
          └─────────┬──────────┘
                    │
      ┌─────────────┼─────────────────┬────────────┬──────────────┐
      │             │                 │            │              │
┌─────▼─────┐ ┌─────▼─────┐   ┌───────▼────┐ ┌─────▼─────┐  ┌─────▼─────┐
│ greeting  │ │    rag    │   │ inscription│ │  results  │  │  handoff  │
└───────────┘ └─────┬─────┘   └─────┬──────┘ └─────┬─────┘  └───────────┘
                    │               │              │
              ┌─────▼──────┐  ┌─────▼──────┐ ┌─────▼──────┐
              │ Retriever  │  │ DataSource │ │ DataSource │
              │ (pgvector) │  │  (adapter) │ │  (adapter) │
              └────────────┘  └─────┬──────┘ └─────┬──────┘
                                    │              │
                       ┌────────────┴──────────────┴────────┐
                       │     ADAPTERS (swap-ready)          │
                       │  Auth · Messaging · OCR · Payment  │
                       │  DataSource                        │
                       └────────────┬───────────────────────┘
                                    │
                       ┌────────────▼─────────────┐
                       │   STUB o REAL (por env)  │
                       │   - Mock servicios dev   │
                       │   - Entra-ID / Google    │
                       │   - Meta Business API    │
                       │   - AWS/Azure/GCP OCR    │
                       │   - BBVA/BCP API         │
                       │   - CRM admisión UPLA    │
                       └──────────────────────────┘

         ┌──────────────── OBSERVABILIDAD ────────────────────┐
         │  Prometheus (métricas) · Grafana (dashboards)      │
         │  Loki (logs) opcional · Alerts (día 5)             │
         └────────────────────────────────────────────────────┘
```

---

## 3. El contrato swap-ready

Todo servicio externo se declara como **interfaz abstracta** en `apps/api/app/adapters/base.py`. Hay 5 interfaces:

| Interfaz            | Para qué                                    | Implementación stub (v0.3) | Implementación real (post-v0.3)              |
|---------------------|---------------------------------------------|----------------------------|----------------------------------------------|
| `AuthAdapter`       | Autenticación de usuarios + roles           | `StubAuthAdapter` con 3 usuarios hardcodeados | OIDC (Entra ID, Google Workspace, Keycloak) |
| `MessagingAdapter`  | Envío de mensajes (WhatsApp, Email, SMS)    | `StubMessagingAdapter` que loguea           | Meta Business API, SendGrid, Twilio          |
| `OCRAdapter`        | Extracción de datos de documentos          | `StubOCRAdapter` con reglas regex sobre nombre de archivo | AWS Textract, Azure Document Intelligence, Google Vision |
| `PaymentAdapter`    | Validación y conciliación de pagos          | `StubPaymentAdapter` con mock de transacciones | BCP API, BBVA API, Caja UPLA                 |
| `DataSourceAdapter` | Acceso a datos operativos (postulantes, resultados) | `SyntheticDataSource` generado por `apps/data-gen` | CRM / BD de admisión UPLA                   |

**El swap es en configuración, no en código**: el archivo `apps/api/app/config/adapters.yaml` mapea cada interfaz a su implementación activa. Cambiar `auth: stub` por `auth: azure_ad` (y añadir las credenciales en variables de entorno) habilita el servicio real sin tocar ni una línea de lógica de agentes.

---

## 4. Los 7 Ejes de v0.2 — alcance de v0.3

### Eje 1 — Grounding institucional completo ✅ (mergeado v0.2.0-eje1)
- 14 fichas SGC + 36 indicadores + 18 riesgos AMFE indexados
- CI `rag-eval` activo con umbrales enforcados

### Eje 2 — SSO + autorización por roles (Día 2 de v0.3)
- `AuthAdapter` con 3 roles: postulante · staff · admin
- Middleware que extrae identidad y propaga a los agentes
- Filtros de `sensitivity` activados (desbloquea los chunks AMFE para staff/admin)
- Panel admin diferenciado por rol
- Entregado como **stub-ready**: mock OIDC provider local; adapters reales (Entra ID, Google) documentados para activación posterior

### Eje 3 — WhatsApp Business productivo (Día 3 de v0.3)
- Endpoint webhook con validación de firma Meta
- Parser bidireccional de mensajes (texto, media, quick replies)
- `MessagingAdapter.send_whatsapp()` con stub (loguea) y adapter real (Meta Graph API) documentado
- Rate limiting y estado de conversación por teléfono
- Entregado como **stub-ready**: webhook funcional, mock de Meta; conectar cuenta real es cambio de config

### Eje 4 — Retriever multilingüe + reranker (Día 3 de v0.3)
- Migración del embedder: `BAAI/bge-small-en-v1.5` (384d, EN) → `BAAI/bge-m3` (1024d, multilingüe)
- Añade reranker `BAAI/bge-reranker-v2-m3` sobre top-20 → top-5 final
- Re-baseline completo sobre el golden set v0.2 (102 queries)
- Nuevo CI `rag-eval` con umbrales elevados (esperable +10-15pp en Hit rate)

### Eje 5 — OCR de DNI (Día 4 de v0.3)
- `OCRAdapter` con 3 implementaciones:
  - `StubOCRAdapter` (regex sobre filename, para dev)
  - `MockOCRAdapter` (devuelve data sintética predefinida)
  - Adapters reales (Textract/Azure DocIntel/Vision) **documentados pero no activados**
- Generador de imágenes sintéticas de DNI peruano
- Endpoint `POST /api/v1/ocr/dni` con validación de campos extraídos
- Entregado como **stub-ready**

### Eje 6 — Observabilidad (Día 1 + consolidación Día 5)
- Prometheus instrumentado en TODOS los agentes y endpoints (Día 1)
- Grafana con 4 dashboards:
  - **Operacional**: request rate, error rate, latency p50/p95/p99 por endpoint
  - **Calidad RAG**: hit rate, recall, MRR, citation match live
  - **Embudo**: inscripciones por etapa, drop-off, tiempos promedio
  - **Agentes**: invocaciones por agente, tasa de handoff, intents más frecuentes
- Alerting: definido pero no activado (stub-ready; se activa post-v0.3 con canales reales)

### Eje 7 — Analytics + UX refinada (Día 4 de v0.3)
- Panel admin extendido con analytics del embudo (conversión por etapa, drop-offs, tiempos)
- Refinamientos UX: modo oscuro, accesibilidad A11Y básica (contraste, keyboard nav, ARIA labels)
- Filtros de analytics por fecha, modalidad, canal, carrera

---

## 5. Feature flags

Todos los componentes nuevos de v0.3 se activan/desactivan por feature flag, definidos en `apps/api/app/config/features.py` y documentados en `apps/api/app/config/features.yaml`. Esto permite:

- Mergear código sin que el comportamiento cambie en producción hasta que se habilite explícitamente
- Rollback instantáneo (bajar un flag en vez de revertir código)
- A/B testing cuando se tenga tráfico real

Flags definidos:

| Flag                           | Default | Qué habilita                                    |
|--------------------------------|---------|-------------------------------------------------|
| `eje2.sso.enabled`             | `false` | Auth middleware y filtros por rol               |
| `eje3.whatsapp.webhook.enabled`| `false` | Endpoint webhook de WhatsApp                    |
| `eje4.reranker.enabled`        | `false` | Reranker cross-encoder sobre resultados top-20  |
| `eje5.ocr.enabled`             | `false` | Endpoint de OCR                                 |
| `eje6.observability.enabled`   | `true`  | Instrumentación Prometheus (seguro por default) |
| `eje7.admin.analytics.enabled` | `false` | Panel de analytics en admin                     |
| `eje7.ux.darkmode.enabled`     | `true`  | Modo oscuro en el frontend                      |

---

## 6. Data sintética

Ubicada en `apps/data-gen/`. Diseñada para:

- **Reproducible**: todos los generadores aceptan una semilla fija
- **Escalable**: configurable en volumen (5k, 50k, 500k registros)
- **Plausible**: distribuciones calibradas sobre lo que sabemos del ecosistema UPLA Junín
- **Segura**: DNIs en rango 99XXXXXX (fuera de RENIEC real), nombres combinados de listas seguras sin corresponder a personas reales, teléfonos con prefijo 999-999, emails `@test.synthetic.upla.local` (dominio ficticio)

Generadores incluidos:

- `postulantes.py` — 5000 perfiles con edad, sexo, carrera, modalidad, canal correspondiente
- `inscripciones.py` — flujos completos con tiempos, estados, errores (algunos propositalmente incompletos para probar validaciones)
- `pagos.py` — transacciones con N° operación bancaria sintético (BBCP-, BBVA-, SCB-, BNP-), fechas, montos
- `interacciones_chat.py` — conversaciones sintéticas con los 7 agentes (usadas en tests y para precargar el dashboard de embudo)

---

## 7. Observabilidad — métricas instrumentadas

En `apps/api/app/observability/metrics.py`. Convenciones estándar Prometheus:

| Nombre                             | Tipo       | Labels                               | Qué mide |
|------------------------------------|------------|--------------------------------------|----------|
| `http_requests_total`              | Counter    | method, path, status                 | Requests totales por endpoint |
| `http_request_duration_seconds`    | Histogram  | method, path                         | Latencia por endpoint |
| `agent_invocations_total`          | Counter    | agent, intent                        | Invocaciones por agente especializado |
| `agent_duration_seconds`           | Histogram  | agent                                | Tiempo de respuesta por agente |
| `rag_retrieval_duration_seconds`   | Histogram  | source_type                          | Tiempo de recuperación vectorial |
| `rag_chunks_retrieved`             | Histogram  | source_type                          | Cuántos chunks recupera por query |
| `llm_duration_seconds`             | Histogram  | model, operation                     | Tiempo de respuesta del LLM |
| `llm_tokens_total`                 | Counter    | model, operation, direction          | Tokens consumidos/generados |
| `handoff_total`                    | Counter    | reason                               | Derivaciones a humano |
| `intent_classifications_total`     | Counter    | intent, mechanism                    | Clasificaciones (heurística vs LLM) |
| `embudo_stage_transitions_total`   | Counter    | from_stage, to_stage                 | Transiciones del embudo de admisión |

Endpoint expuesto en `GET /metrics` (standard Prometheus format).

---

## 8. Criterios de aceptación v0.3

Para que v0.3 se considere **completada**:

1. ✅ Los 7 Ejes tienen adapters definidos y al menos stub funcional
2. ✅ `docker compose up -d` levanta el stack completo (api + web + postgres + prometheus + grafana) sin error
3. ✅ Todos los tests pasan en CI (unitarios + integración + rag-eval)
4. ✅ Al menos 2 dashboards de Grafana muestran datos en vivo (poblados por tráfico sintético)
5. ✅ El flujo end-to-end del postulante (saludo → inscripción → confirmación) funciona en el frontend
6. ✅ Panel admin diferencia contenido por rol (postulante vs. staff vs. admin)
7. ✅ Documentación `ARCHITECTURE.md` + `README_DIA{N}.md` completa
8. ✅ Release `v0.3.0` taggeado con changelog consolidado

---

## 9. Qué queda post-v0.3 (explícitamente diferido)

Para que la Oficina sepa qué pedir cuando quiera pasar a producción real:

- **Activación de WhatsApp Business** (gestión 2-4 semanas con Meta, requiere documentación institucional)
- **Activación de SSO institucional** (decisión y configuración por Oficina de Informática UPLA)
- **Contrato de servicio OCR** (decisión de proveedor — AWS/Azure/Google — por la Oficina)
- **Integración con BD real del CRM de admisión**
- **Integración con APIs de Caja/Tesorería UPLA para conciliación automática de pagos**
- **Carga de línea base real de los 11 indicadores de procesos misionales del SGC**
- **Definición de códigos del Plan Estratégico 2024-2028** para vincular procesos
- **Plan de pruebas con postulantes reales** (post-sign-off institucional)
- **Políticas de privacidad y consentimiento** (adaptadas a Ley N.° 29733)
- **Backup y disaster recovery** (depende de hosting final — on-prem UPLA vs. cloud)

---

**Referencias:**
- Reglamento General de Admisión UPLA — Res. 311-2025-CU-UPLA
- SGC-FC-PADM v02 (14 fichas), SGC-IND-PADM v02 (36 indicadores), SGC-GDR-PADM-01 v02 (18 riesgos AMFE)
- Informe Final Fase 3 — J&G Multiservicios Int. (10/11/2026)
- Norma Técnica N.° 002-2025-PCM-SGP
- Ley N.° 29733 (Protección de Datos Personales)
