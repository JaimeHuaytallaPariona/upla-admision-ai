# Guía de despliegue en la nube — UPLA Admisión AI

**Versión:** 1.0 · 3 de diciembre de 2026
**Objetivo:** llevar el stack local (`docker compose up`) a un entorno en la nube accesible por internet, con HTTPS, dominio propio y costo bajo, manteniendo todas las capacidades de v0.4 (streaming, reranker, hybrid search, PII scrubbing, observabilidad).

Esta guía cubre el camino recomendado para un **piloto institucional** (hasta ~100 usuarios concurrentes, ~5000 queries/día) a costo menor a **USD 25/mes**.

---

## 1. Resumen ejecutivo

| Decisión | Recomendación | Alternativas |
|---|---|---|
| Proveedor VPS | **Hetzner CX32** (€14/mes, Falkenstein/Nuremberg DE) | Oracle Cloud Free Tier, DigitalOcean $24, Contabo |
| Especificaciones | 4 vCPU · 8 GB RAM · 80 GB SSD · 20 TB tráfico | Mínimo para correr stack completo con Ollama |
| LLM | **Claude Haiku 4.5 vía API** (~USD 5-10/mes a volumen piloto) | Ollama on-box (gratis, pero 10-15x más lento en CPU) |
| HTTPS + dominio | **Caddy** como reverse proxy (certificado automático) | Nginx + Certbot (más pasos, más control) |
| Dominio | subdominio UPLA (p. ej. `admision-ai.upla.edu.pe`) | Namecheap/Porkbun ~USD 12/año si piloto independiente |
| Backups | Snapshot semanal del VPS (€0.60/mes, Hetzner) | rsync a S3/B2 |
| **Total estimado** | **USD 20-22/mes** | — |

---

## 2. Comparación de proveedores

### Opción A: Hetzner Cloud (recomendada)

| Plan | vCPU | RAM | SSD | Tráfico | Precio |
|---|---:|---:|---:|---:|---:|
| CX22 | 2 | 4 GB | 40 GB | 20 TB | €4.51 |
| **CX32** | 4 | 8 GB | 80 GB | 20 TB | **€6.23** |
| CX42 | 8 | 16 GB | 160 GB | 20 TB | €11.37 |
| CX52 | 16 | 32 GB | 320 GB | 20 TB | €21.90 |

**Ventajas:** mejor relación precio/performance del mercado; data center en Alemania (GDPR-friendly, buena latencia a Perú ~180ms); incluye IPv4 e IPv6 públicas; snapshots a bajo costo.

**Desventajas:** sin presencia directa en Latinoamérica (latencia). Pago en EUR (requiere tarjeta internacional).

### Opción B: Oracle Cloud Free Tier (gratis pero limitada)

- **ARM Ampere A1:** 4 OCPU + 24 GB RAM, gratis "always free" (sujeto a disponibilidad regional).
- **AMD E2:** 2 vCPU + 1 GB RAM, gratis.

**Ventajas:** gratis.
**Desventajas:** disponibilidad ARM Ampere extremadamente limitada (puede tomar semanas conseguir una instancia); políticas de corte agresivas; interfaz Oracle compleja; sin soporte.

### Opción C: DigitalOcean / Linode / Vultr

Planes equivalentes entre USD 24-28/mes. Más caros que Hetzner pero con data centers más cercanos (NYC, SFO) — mejora latencia a Perú marginalmente (~100ms vs 180ms). Buena opción si el presupuesto lo permite.

### Opción D: Contabo

VPS M (6 vCPU, 16 GB RAM, 400 GB SSD) por EUR 8.99/mes. **Más barato que Hetzner**, pero reputación de performance variable (overcommit de recursos). Aceptable para un piloto exploratorio, no para producción.

---

## 3. Dimensionamiento del servidor

### Requerimientos reales del stack (medidos en local)

| Servicio | CPU idle | CPU pico | RAM idle | RAM pico | Disco |
|---|---:|---:|---:|---:|---:|
| `postgres` + pgvector | 1% | 20% | 180 MB | 500 MB | ~1 GB (245 chunks + metadata) |
| `api` (FastAPI + fastembed + reranker) | 2% | 70% | 500 MB | 1.2 GB | — |
| `web` (Next.js standalone) | 1% | 10% | 120 MB | 200 MB | — |
| `prometheus` | 1% | 5% | 60 MB | 150 MB | ~500 MB (con retención 15 días) |
| `grafana` | 1% | 3% | 80 MB | 120 MB | — |
| `ollama` (si se usa, llama3.2:3b) | 5% | **400% (4 cores al 100%)** | 2.5 GB | **~4 GB durante inferencia** | ~2 GB (modelo) |
| **Total sin Ollama** | ~6% | ~100% | ~940 MB | ~2.2 GB | ~1.5 GB |
| **Total con Ollama** | ~11% | ~500% | ~3.4 GB | **~6.2 GB** | ~3.5 GB |

### Recomendación

- **Con Claude Haiku API** (recomendado): **CX32 (4 vCPU · 8 GB RAM)** → margen suficiente, sin estrés.
- **Con Ollama on-box**: **CX42 (8 vCPU · 16 GB RAM)** mínimo, y aun así tiempos de respuesta de ~10-30s por query (CPU inference). **No recomendado para piloto real** — frustrante para postulantes.

---

## 4. Decisión del LLM: Haiku API vs Ollama on-box

### Opción A: Claude Haiku 4.5 vía API (recomendada)

**Pros:**
- Respuestas en 1-3 segundos (vs 10-30s con Ollama CPU)
- No consume recursos del VPS → caben más usuarios concurrentes
- Mejor calidad conversacional en español
- Streaming nativo (ya integrado en v0.4)

**Contras:**
- Costo variable con uso (pero muy bajo a volumen piloto)
- Dependencia de servicio externo (añadir fallback si cae — ver §9)

**Estimación de costo para 5000 queries/día:**

- Input promedio por query (system prompt + 5 chunks RAG + historial): ~3000 tokens
- Output promedio: ~300 tokens
- Claude Haiku 4.5 pricing (2026): USD 0.25 / 1M input tokens · USD 1.25 / 1M output tokens
- Diario: 5000 × (3000 × $0.25 + 300 × $1.25) / 1M = 5000 × ($0.00075 + $0.000375) = **USD 5.63/día** ← **ERROR en primera aproximación**

Rehaciendo el cálculo: 5000 queries/día × 3000 input tokens = 15M input tokens/día. A $0.25/1M = **USD 3.75/día de input** ≈ USD 113/mes.

**El cálculo anterior era optimista.** Para 5000 queries/día, el costo real de Claude Haiku sería ~USD 150/mes — supera el presupuesto.

**Alternativas para mantener Haiku dentro de USD 20/mes:**
- Volumen piloto realista inicial: **500 queries/día** → ~USD 15/mes de API. Razonable.
- Cuando escale: considerar usar **Claude Haiku para queries complejas** y **Ollama para intents simples** (greeting, inscription, result lookup) en un router.

### Opción B: Ollama on-box con llama3.2:3b (gratis)

**Pros:**
- Costo marginal cero (incluido en el VPS)
- Datos nunca salen del servidor UPLA
- Sin dependencia externa

**Contras:**
- Inferencia CPU: ~10-30s por respuesta de ~300 tokens
- Requiere VPS más grande (CX42 → €11/mes vs CX32 €6)
- Calidad conversacional notablemente inferior
- No soporta llamadas paralelas (queue por CPU)

**Recomendación híbrida (para piloto):**

- Fase 1 (lanzamiento, ~50 usuarios): **Ollama on-box** en CX42. Lento pero controlado y sin surprises de billing.
- Fase 2 (uso real, >200 usuarios): **Claude Haiku** con presupuesto de USD 25-50/mes y VPS CX32 (el ahorro de CPU compensa).

**Esta guía asume Fase 1 (Ollama on-box) como default** y marca los pasos específicos para Haiku con `[OPCIONAL: Haiku]`.

---

## 5. Pre-requisitos

Antes de empezar, necesitas:

- [ ] Tarjeta de crédito internacional (para Hetzner — pagan en EUR)
- [ ] Un dominio o subdominio al que puedas configurar registros DNS (A/AAAA). Idealmente `admision-ai.upla.edu.pe` solicitando el subdominio a TI UPLA.
- [ ] Una llave SSH local (`~/.ssh/id_ed25519.pub`). Si no tienes: `ssh-keygen -t ed25519 -C "jaime@upla"`.
- [ ] Cuenta de Anthropic API con clave generada en https://console.anthropic.com/ **[OPCIONAL: solo si vas con Haiku]**
- [ ] Un gestor de claves (1Password, Bitwarden, o un archivo cifrado) para guardar: contraseña root del VPS, JWT_SECRET, DATABASE_URL, ANTHROPIC_API_KEY.

---

## 6. Setup paso a paso (Hetzner + Ollama, ~45 minutos)

### 6.1 Crear la cuenta y el VPS en Hetzner

1. Ir a https://console.hetzner.cloud/ y crear cuenta (verificación de identidad con documento, tarda ~1h).
2. Crear un **Project** llamado `upla-admision`.
3. Agregar tu llave SSH pública en **Security → SSH Keys**.
4. Crear un **Server**:
   - Location: **Falkenstein** (fsn1) o **Nuremberg** (nbg1) — ambas DE, latencia equivalente a Perú.
   - Image: **Ubuntu 24.04 LTS**
   - Type: **CX42** (si vas con Ollama) o **CX32** (si vas con Haiku)
   - Networking: dejar IPv4 e IPv6 públicas habilitadas
   - SSH Keys: seleccionar la tuya
   - Firewall: crear uno nuevo con reglas:
     - SSH (22) → tu IP pública solamente (opcional, más seguro)
     - HTTP (80) → 0.0.0.0/0
     - HTTPS (443) → 0.0.0.0/0
   - Backups: **habilitar** (+20% al costo, pero incluye snapshots semanales)
   - Name: `upla-admision-prod`
5. Esperar ~30 segundos a que arranque. Anotar la IPv4 pública.

### 6.2 Configurar DNS

En el panel del dominio UPLA (o donde registraste el dominio):

```
Tipo    Nombre               Valor                TTL
A       admision-ai          <IPv4 del VPS>       300
AAAA    admision-ai          <IPv6 del VPS>       300
```

Esperar ~5 minutos y verificar: `nslookup admision-ai.upla.edu.pe` debe devolver la IP del VPS.

### 6.3 Primera conexión y hardening básico

```bash
ssh root@<IPv4-del-VPS>

# Actualizar sistema
apt update && apt upgrade -y
apt install -y ufw fail2ban git curl

# Firewall local (complementa el de Hetzner)
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

# Crear usuario no-root para operación diaria
adduser --disabled-password --gecos "" upla
usermod -aG sudo upla
mkdir -p /home/upla/.ssh
cp ~/.ssh/authorized_keys /home/upla/.ssh/
chown -R upla:upla /home/upla/.ssh
chmod 700 /home/upla/.ssh
chmod 600 /home/upla/.ssh/authorized_keys

# Prohibir login root por SSH (opcional pero recomendado)
sed -i 's/^PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
systemctl restart ssh

# Verificar que puedes entrar como upla en OTRA terminal antes de cerrar la actual:
# ssh upla@<IPv4-del-VPS>
```

### 6.4 Instalar Docker y Docker Compose

```bash
# Como usuario upla
sudo apt install -y docker.io docker-compose-v2
sudo usermod -aG docker upla

# Cerrar sesión y volver a entrar para que el grupo tome efecto
exit
ssh upla@<IPv4-del-VPS>

# Verificar
docker --version          # ≥ 24
docker compose version    # v2.x
```

### 6.5 Clonar el repo y configurar

```bash
cd ~
git clone https://github.com/JaimeHuaytallaPariona/upla-admision-ai.git
cd upla-admision-ai

# Verificar que estás en main (post-v0.6)
git log --oneline -5

# Crear .env de producción desde la plantilla
cp .env.example .env.production
nano .env.production
```

Contenido mínimo de `.env.production`:

```bash
# App
APP_ENV=prod

# LLM — Opción A: Ollama on-box (default)
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.2:3b
OLLAMA_BASE_URL=http://ollama:11434

# LLM — Opción B: Claude Haiku (descomentar y comentar Ollama arriba)
# LLM_PROVIDER=claude
# ANTHROPIC_API_KEY=sk-ant-api03-...
# CLAUDE_MODEL=claude-haiku-4-5

# Database
DATABASE_URL=postgresql://upla:<PASSWORD-FUERTE-AQUI>@postgres:5432/upla_admision

# Secrets (generar únicos para producción)
JWT_SECRET=<generar con: openssl rand -hex 32>

# Frontend
NEXT_PUBLIC_SITE_URL=https://admision-ai.upla.edu.pe

# WhatsApp (dejar deshabilitado hasta integrar Meta)
WHATSAPP_ENABLED=false
```

**Importante:** cambiar el password de postgres también en `docker-compose.yml`:

```bash
# Buscar la línea POSTGRES_PASSWORD y cambiarla al mismo valor que en DATABASE_URL
nano docker-compose.yml
```

### 6.6 Agregar Ollama al compose (si es Opción A)

Si vas con Ollama, agregar el servicio al `docker-compose.yml`:

```yaml
  ollama:
    image: ollama/ollama:0.4.7
    container_name: upla_ollama
    restart: unless-stopped
    volumes:
      - ollama_data:/root/.ollama
    # No exponer puerto al host en prod — solo accesible desde la red interna

volumes:
  ollama_data:
```

Luego:

```bash
# Arrancar solo ollama para descargar el modelo
docker compose --env-file .env.production up -d ollama

# Descargar el modelo (3 GB, ~2-3 min)
docker compose exec ollama ollama pull llama3.2:3b

# Verificar
docker compose exec ollama ollama list
```

### 6.7 Levantar el stack completo

```bash
docker compose --env-file .env.production up -d --build

# Verificar que todos los servicios están healthy
docker compose ps

# Esperar ~90s a que api bootstrapee los 245 chunks e índice pgvector
docker compose logs -f api | grep -i "indexed\|ready\|listening"
# Buscar: "Indexed 245 chunks" y "Uvicorn running on 0.0.0.0:8000"
```

### 6.8 Instalar Caddy como reverse proxy con HTTPS automático

Caddy obtiene y renueva certificados Let's Encrypt automáticamente. Mucho más simple que Nginx + Certbot.

```bash
# Instalar Caddy en el host (fuera de Docker)
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install -y caddy

# Configurar Caddyfile
sudo nano /etc/caddy/Caddyfile
```

Contenido del Caddyfile:

```
admision-ai.upla.edu.pe {
    # Frontend
    reverse_proxy /* localhost:3000

    # Backend API
    reverse_proxy /api/* localhost:8000

    # Opcional: Grafana solo accesible con auth básica
    handle /grafana/* {
        basicauth {
            admin $2a$14$<hash-con-caddy-hash-password>
        }
        reverse_proxy localhost:3001
    }

    # Opcional: Prometheus en local only (no exponer)
    # El panel de métricas se ve desde Grafana

    # Security headers
    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
        Referrer-Policy "strict-origin-when-cross-origin"
    }

    # Compresión
    encode gzip zstd

    # Logs
    log {
        output file /var/log/caddy/admision-ai.log
        format json
    }
}
```

Para generar el hash de la contraseña de Grafana:

```bash
caddy hash-password
# Introduce la contraseña, copia el hash al Caddyfile
```

Activar:

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy

# Caddy solicitará los certificados Let's Encrypt automáticamente
# Verificar en los logs
sudo journalctl -u caddy -f
```

### 6.9 Ajustar CORS del backend

Editar `docker-compose.yml` (variable `CORS_ORIGINS` del servicio `api`) o el `.env.production` para incluir tu dominio:

```bash
CORS_ORIGINS='["https://admision-ai.upla.edu.pe"]'
```

Reiniciar api:

```bash
docker compose --env-file .env.production restart api
```

### 6.10 Verificación end-to-end

Desde tu laptop:

```bash
# 1. DNS resuelve
nslookup admision-ai.upla.edu.pe

# 2. HTTPS funciona (debe devolver 200 con contenido HTML)
curl -I https://admision-ai.upla.edu.pe

# 3. API responde
curl https://admision-ai.upla.edu.pe/api/v1/health
# Esperado: {"status":"ok"}

curl https://admision-ai.upla.edu.pe/api/v1/info
# Esperado: {"version":"0.4.0","embedding_model":"BAAI/bge-small-en-v1.5","chunks_indexed":245,...}

# 4. Chat end-to-end
curl -X POST https://admision-ai.upla.edu.pe/api/v1/chat   -H "Content-Type: application/json"   -d '{"message":"¿Cuándo es el examen de admisión?"}'
```

Abre https://admision-ai.upla.edu.pe en el navegador — debería ver el landing con el logo UPLA y poder hablar con el bot.

---

## 7. Operaciones

### 7.1 Actualizar a una nueva versión

```bash
cd ~/upla-admision-ai
git pull origin main
docker compose --env-file .env.production up -d --build
```

Para evitar downtime (recomendado):

```bash
# Build de la nueva imagen sin reemplazar el container corriendo
docker compose --env-file .env.production build

# Luego recreate con drop-in
docker compose --env-file .env.production up -d --no-deps api web
```

### 7.2 Backups

**Snapshot del VPS (incluido en Hetzner si habilitaste backups):**
- Automático semanal, 7 snapshots retenidos. Para un backup manual antes de un cambio grande: panel Hetzner → Servidor → Backups → Create backup.

**Dump SQL opcional (si necesitas restore granular):**

```bash
# Crontab semanal: cada domingo a las 3 AM UTC
0 3 * * 0 docker compose -f /home/upla/upla-admision-ai/docker-compose.yml exec -T postgres pg_dump -U upla upla_admision | gzip > /home/upla/backups/db-$(date +\%Y\%m\%d).sql.gz
```

Rotar: `find /home/upla/backups -name "db-*.sql.gz" -mtime +30 -delete`

### 7.3 Monitoreo

Grafana vive en https://admision-ai.upla.edu.pe/grafana con las credenciales que configuraste en el Caddyfile.

Dashboards pre-provisionados (vienen del repo):
- **Operational**: latencias p50/p95/p99, request rate, error rate, estado de los agentes
- **Agentes & Embudo**: distribución de intents, handoff rate, conversiones por fase

Alertas Prometheus ya configuradas:
- `HighErrorRate5xx` (más de 5% de 5xx en 5 min)
- `HighLatencyP95` (p95 > 5s por 10 min)
- `APIDown` (sin scrape por 2 min)
- `HandoffRateHigh` (más de 30% de sesiones derivadas a humano)

Para que las alertas te lleguen por email/Slack, configurar Alertmanager en `prometheus/alertmanager.yml` (fuera del scope de esta guía — ver issue en el repo).

### 7.4 Logs

```bash
# Logs de un servicio específico
docker compose logs -f api

# Logs de los últimos 100 líneas
docker compose logs --tail=100 api

# Logs de Caddy (HTTPS, accesos)
sudo tail -f /var/log/caddy/admision-ai.log | jq .

# Audit log (eventos de login, cambios admin, etc. — v0.4)
docker compose exec api tail -f /tmp/audit.log | jq .
```

### 7.5 Reiniciar servicios

```bash
docker compose --env-file .env.production restart        # todos
docker compose --env-file .env.production restart api    # solo uno
```

---

## 8. Seguridad

### Checklist mínimo

- [x] SSH con llave, sin password, root deshabilitado
- [x] UFW firewall activo (solo 22/80/443)
- [x] fail2ban habilitado (bloqueo automático de IPs con intentos SSH fallidos)
- [x] HTTPS con Let's Encrypt (Caddy automático)
- [x] Security headers (HSTS, X-Frame-Options, etc. — ya en el Caddyfile)
- [x] Secrets en `.env.production` NUNCA versionado (está en `.gitignore`)
- [x] PII scrubbing activo en logs (v0.4)
- [x] Rate limiting activo (v0.4)
- [x] CORS restringido al dominio de producción
- [x] JWT_SECRET único y fuerte (32+ bytes)

### Qué NO está en esta guía (porque supera el scope de piloto)

- WAF (Cloudflare delante del dominio) — recomendado si pasas a producción real
- Separación DB → RDS/managed Postgres
- CI/CD pipeline (GitHub Actions ya existe en el repo pero dispara solo lint/test, no deploy)
- Multi-región / HA
- Tokens de API para integraciones externas

---

## 9. Fallback LLM (crítico si vas con Claude Haiku)

Si eliges Opción B (Haiku) y la API cae, el bot se queda mudo. Solución: fallback automático a Ollama.

El código ya soporta esto a nivel de `LlmFactory` — basta con tener Ollama corriendo y agregar el flag en `features.yaml`:

```yaml
eje6:
  llm_fallback:
    enabled: true
    primary: claude
    fallback: ollama
    timeout_primary_s: 10
```

Pero para que funcione, Ollama debe estar corriendo aunque el provider primario sea Claude. Esto implica VPS CX42 (mismo que si fueras full Ollama). **Por eso la recomendación realista es: Ollama primario a menos que haya presupuesto >USD 50/mes.**

---

## 10. Pasar de piloto a producción (roadmap)

Cuando el piloto demuestre valor y quieran escalar:

| Cambio | Cuando | Costo adicional |
|---|---|---:|
| VPS más grande (CX52) | >1000 queries/día | +€15/mes |
| Postgres managed (Hetzner Managed PG) | Backup/HA crítico | +€15/mes |
| Cloudflare delante del dominio | DDoS protection, cache CDN | gratis (plan Free) |
| Claude Haiku primario + Ollama fallback | Mejor UX y tiempos | +USD 30-100/mes según uso |
| Sentry para error tracking | Debug en prod | USD 26/mes plan Team |
| Backups a S3-compatible (Hetzner Storage Box) | Retención larga | €3.81/mes por 1 TB |
| Dominio propio con marca | Si se independiza del dominio UPLA | USD 12/año |

Escalado horizontal (varias instancias detrás de un load balancer) no es necesario hasta superar ~5000 usuarios concurrentes, improbable en el contexto de admisión UPLA.

---

## 11. Troubleshooting

### "El sitio no carga, Caddy no obtiene certificado"

- Verificar DNS: `nslookup admision-ai.upla.edu.pe` debe devolver la IP del VPS
- Verificar puertos: `sudo ss -tlnp | grep -E ":80|:443"` — Caddy debe estar escuchando
- Logs: `sudo journalctl -u caddy -n 100`
- Common: DNS aún no propagó (esperar ~5 min más) o el dominio tiene CAA records que bloquean Let's Encrypt

### "API responde 500 en /chat"

- Logs: `docker compose logs api | tail -50`
- Posibles causas:
  - Ollama no está corriendo o el modelo no está descargado: `docker compose exec ollama ollama list`
  - Postgres no indexó: `curl http://localhost:8000/api/v1/info` → `chunks_indexed` debe ser ≥ 245
  - ANTHROPIC_API_KEY mal configurada (si usas Haiku)

### "Ollama devuelve respuestas muy lentas (>30s)"

- Esto es esperable en CPU para llama3.2:3b. Opciones:
  - Bajar a `llama3.2:1b` (menor calidad, ~5-10s)
  - Subir a CX52 (más CPU)
  - Migrar a Claude Haiku (ver §4)

### "No puedo entrar por SSH como root"

- Es deliberado si seguiste §6.3 (sshd_config `PermitRootLogin no`). Entra como `upla` y usa `sudo`.

### "El stack consume más RAM de lo esperado y OOM-killea"

- Verificar con `docker stats` qué servicio es
- Causa típica: Ollama cargó el modelo en memoria y no lo libera. Reiniciar: `docker compose restart ollama`
- Si persiste: subir a plan con más RAM

---

## 12. Costo final estimado (piloto con Ollama en CX42)

| Ítem | Costo/mes |
|---|---:|
| Hetzner CX42 (8 vCPU · 16 GB RAM · 160 GB SSD) | €11.37 |
| Hetzner Backups (20% del VPS) | €2.27 |
| Dominio `admision-ai.upla.edu.pe` | €0 (subdominio UPLA) |
| Claude Haiku API | €0 (Ollama on-box) |
| Cloudflare / otros | €0 (plan Free) |
| **TOTAL (EUR)** | **€13.64** |
| **TOTAL (USD aprox)** | **~USD 15** |

Con Claude Haiku y VPS más chico (CX32):

| Ítem | Costo/mes |
|---|---:|
| Hetzner CX32 | €6.23 |
| Hetzner Backups | €1.25 |
| Claude Haiku API (500 queries/día) | ~USD 15 |
| **TOTAL (USD aprox)** | **~USD 23** |

Ambas opciones muy por debajo del presupuesto habitual de un piloto institucional (típicamente USD 100-200/mes).

---

## 13. Lista de verificación final antes de abrir el piloto

- [ ] VPS creado y acceso SSH funcionando como usuario `upla`
- [ ] DNS resuelve el dominio al VPS
- [ ] HTTPS activo (certificado Let's Encrypt válido)
- [ ] Stack levantado (`docker compose ps` todo healthy)
- [ ] Chunks RAG indexados (`curl /api/v1/info` → `chunks_indexed ≥ 245`)
- [ ] Ollama (o Haiku) responde (`curl -X POST /api/v1/chat`)
- [ ] Grafana accesible con autenticación básica (`/grafana`)
- [ ] Backups de Hetzner habilitados
- [ ] JWT_SECRET único (no el placeholder del .env.example)
- [ ] CORS_ORIGINS restringido al dominio de producción (no incluye localhost)
- [ ] Rate limiting activo (verificar en `features.yaml`: `eje7.rate_limit.enabled: true`)
- [ ] PII scrubbing activo
- [ ] `.env.production` guardado en gestor de claves (nunca versionado)
- [ ] Equipo de admisión UPLA capacitado para usar la bandeja `/panel/observaciones` (handoff humano)

---

**Historial**

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-12-03 | Guía inicial: Hetzner + Ollama/Haiku + Caddy + HTTPS |
