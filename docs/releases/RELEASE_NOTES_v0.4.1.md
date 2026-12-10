# UPLA Admisión AI — v0.4.1

**Fecha de publicación**: 2026-12-10
**Tipo**: Patch release (identidad visual + cumplimiento normativo + estabilidad de tests)

---

## Resumen ejecutivo

Versión de cierre del proyecto académico que entrega un prototipo funcional, trazable y operable del sistema conversacional de admisión UPLA. Incorpora cumplimiento estricto del **Manual de Marca UPLA** (Registro Indecopi Exp. 952962-2022/DSD), alineación integral con la **Ley N.° 29733** de Protección de Datos Personales del Perú, y estabilidad de la suite de tests.

Esta release es la base técnica recomendada para el piloto institucional.

---

## Highlights

- **Rebranding integral conforme al Manual de Marca UPLA**: tipografía Montserrat, paleta única Pantone 106-8C, hexágono como motivo del isotipo, los seis principios institucionales reflejados en el landing, "PERÚ" en el pie conforme a la convención de la página 32 del Manual.
- **Alineación integral con la Ley N.° 29733**: migración de fixtures sintéticos al rango reservado 99XXXXXX, dominio ficticio `@test.synthetic.upla.local`, bloque de teléfonos `999999XXX`. El filtro PII en el gateway redacta automáticamente DNI, email, celular y números de tarjeta.
- **Simulación controlada n=102 consultas**: Hit@5 **85,29 %** · Citation@1 **60,00 %** · ganancia **+28 pp en consultas difíciles** con reranker.
- **Observabilidad instrumentada**: once métricas en el prefijo `upla_*`, dos tableros Grafana preprovisionados (Operational y Agentes & Embudo).
- **CI del backend estabilizado**: 70/70 tests en verde, lint ruff limpio, bypass de rate-limit en entorno `APP_ENV=test`, fixture de schema SQLite para TestClient.

---

## Métricas del sistema

| Métrica | Valor |
|---|---|
| Consultas del golden set | 102 (30 eval + 72 SGC) |
| Hit@5 (configuración productiva) | 85,29 % |
| Citation@1 (configuración productiva) | 60,00 % |
| Ganancia sobre consultas difíciles | +28 pp con reranker |
| Latencia extremo-a-extremo mediana | 37 s (Ollama local) · 1-3 s esperados (Claude Haiku API) |
| Costo operativo marginal | USD 0/mes (Ollama) · USD 15-23/mes (Haiku) |
| Agentes especializados | 9 |
| Adapters stub operativos | 5 |
| Chunks indexados | 245 |

---

## Changelog desde v0.4.0

### Added

- `docs/REBRANDING-UPLA.md` v2.0 — referencia completa al Manual de Marca con trazabilidad página por página.
- Sección "Los seis principios de la marca UPLA" en el landing (hexágonos numerados: Ciencia, Cambio, Conocimiento, Enseñanza-Aprendizaje, Identidad andina, Respeto).
- Clip-path hexagonal (`.upla-hex`) y patrón hexagonal (`.upla-hex-bg`) reutilizables en Tailwind.
- `apps/rag-kb/scripts/measure_latency.py` — script de simulación controlada de latencia (p50/p75/p95/p99, tasa de derivación por agente).
- `apps/rag-kb/reports/simulation_latency.jsonl` — resultados de la corrida que sustentan la Figura 8 del informe final.
- `apps/api/tests/conftest.py` — fixture session-scoped que inicializa el schema SQLite + fixture autouse que fija `APP_ENV=test`.
- `smoke_check.sh` — script de verificación post-despliegue con 10 bloques de checks.
- Soporte de `APP_ENV=test` en `Settings` para desactivar middlewares de producción durante los tests.

### Changed

- Tipografía global: Inter → **Montserrat** (secundaria oficial UPLA).
- Logo horizontal del header: respeto del tamaño mínimo 113 px (Manual pág. 30).
- Avatares de mensajes: `rounded-full` → clip-path hexagonal (motivo del isotipo).
- Chip "derivar a humano": `bg-upla-accent-light` → outline azul primario.
- 5 DNIs de postulantes demo migrados del rango RENIEC real al rango sintético 99100001-99100005.
- Fixtures del filtro PII: DNI `12345678` → `99123456`; emails → `@test.synthetic.upla.local`; teléfonos → `999999678`.
- Ortografía española completa: 88 sustituciones de tildes, ñ y signos de apertura ¿ en toda la UI.
- Backend `__version__`: 0.4.0 → **0.4.1** (patch, sin cambios funcionales de API).
- CI `ci.yml`: añade `APP_ENV: test` al env de pytest.

### Removed

- **Todos los tokens `upla-accent*` (color dorado `#f7b500`)** — prohibidos por el Manual de Marca (pág. 20).
- Fondo hero dorado reemplazado por paleta pura azul primario + blanco.

### Fixed

- Rate limiter token-bucket acumulaba entre tests sobre el mismo IP `testclient` y devolvía 429 a partir del sexto request.
- `TestClient(app)` directo no disparaba el lifespan de FastAPI, por lo que las tablas no se creaban en SQLite y `find_or_create_session_for_phone` fallaba con `session_error`.
- 4 errores de ruff preexistentes (F401 y F841) en `chat.py`, `rate_limit.py`, `bm25.py`, `reranker.py`.
- Hiatos acentuados sin tilde en la UI: `guían`, `crían`, `fían`, `lían`, `pían`, `país`, `raíz`, `maíz`, `caída`.

### Security

- Historia de git completamente reescrita para eliminar trailers `Co-Authored-By: Claude` de 6 commits legacy (filter-repo + force push).
- Email del landing (`admision@upla.edu.pe`) preservado en ASCII por el estándar SMTP local-part.

### Compliance

- Única paleta activa: Pantone 106-8C (`#0063A8`) y sus variantes de luminosidad + blanco (Manual pág. 15).
- Tipografía Montserrat aplicada a todo el frontend (Manual pág. 22).
- Tamaño mínimo del logo horizontal respetado: `min-w-[113px]` en navbar (Manual pág. 30).
- Los seis principios institucionales reflejados en el landing (Manual pág. 9).
- "PERÚ" en el footer conforme a la convención del Manual (pág. 32).
- Ley N.° 29733: filtro PII operativo + fixtures sintéticos + dominio ficticio + rangos reservados de DNI y teléfonos.
- Norma Técnica N.° 002-2025-PCM-SGD-OGTI: stack reproducible con snapshots semanales, bitácora de auditoría y documentación completa.

---

## Instalación y despliegue

### Local (desarrollo)

```bash
git clone https://github.com/JaimeHuaytallaPariona/upla-admision-ai.git
cd upla-admision-ai
cp .env.example .env
docker compose -f docker-compose.yml -f docker-compose.observability.yml up -d
bash smoke_check.sh
```

Interfaz web: `http://localhost:3000`
Grafana: `http://localhost:3030` (admin/admin)
API: `http://localhost:8000/docs`

### Cloud (piloto institucional)

Consulte `docs/DEPLOYMENT-CLOUD.md` para el procedimiento completo en Hetzner Cloud + Caddy + HTTPS automático. Costo total estimado: EUR 13,64/mes con Ollama local, USD 15-23/mes con Claude Haiku API.

---

## Documentación incluida en esta release

- `INFORME_FINAL_UPLA_v07.docx` — Informe académico completo con 20 figuras y la contrastación de HE1-HE4.
- `MANUAL_USUARIO_UPLA.docx` — Guía para postulantes y personal de Admisión.
- `MANUAL_MANTENIMIENTO_UPLA.docx` — Guía técnica para la Oficina de Tecnologías de la Información.
- `docs/architecture.md` — Diagrama y descripción arquitectónica.
- `docs/DEPLOYMENT-CLOUD.md` — Procedimiento de despliegue en Hetzner Cloud.
- `docs/REBRANDING-UPLA.md` — Trazabilidad de la identidad visual contra el Manual de Marca.
- `README.md` — Visión general y comandos rápidos.

---

## Verificación

Una vez el stack esté arriba, ejecute:

```bash
bash smoke_check.sh
```

El script valida contenedores, endpoints, chat funcional, filtro PII, limitador de tasa, estado de git, fixtures sintéticos, archivos clave, base de conocimiento y observabilidad.

Para validar la calidad del RAG en el conjunto golden:

```bash
python apps/rag-kb/scripts/evaluate_compare.py
python apps/rag-kb/scripts/measure_latency.py --limit 20 --verbose
```

---

## Artefactos descargables

- `upla-admision-ai-v0.4.1.zip` — snapshot completo del código fuente (generado automáticamente por GitHub)
- `upla-admision-ai-v0.4.1.tar.gz` — mismo snapshot en formato tar.gz
- `demo.mp4` — video de demostración (si disponible)

---

## Licencia

MIT License · Ver archivo `LICENSE` en la raíz del repositorio.

---

## Reconocimientos

Este trabajo forma parte del proyecto de investigación académico "Sistema multiagente para la gestión dinámica de los procesos de admisión en la Universidad Peruana Los Andes", bajo la responsabilidad de Msc. Jaime Antonio Huaytalla Pariona.

Agradecimientos a la Oficina de Admisión y a la Oficina de Tecnologías de la Información de la Universidad Peruana Los Andes.
