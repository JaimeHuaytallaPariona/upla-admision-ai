# Despliegue a Hetzner Cloud — Fase 2 piloto UPLA

Guía paso a paso para dejar la PWA UPLA Admisión AI corriendo en producción con:
- **Hetzner Cloud** (VPS en Finlandia o Alemania)
- **Caddy** como reverse proxy con HTTPS automático (Let's Encrypt)
- **DuckDNS** como DNS gratuito para el piloto técnico
- **Claude Haiku** como LLM (vía API Anthropic)

Tiempo estimado: **90 minutos** si no hay fricciones.

---

## Checklist previo (hacer en cualquier orden)

### 1. Cuenta Hetzner Cloud (15 min)

1. Ir a <https://console.hetzner.cloud/> → **Sign up**
2. Registrarse con correo + crear contraseña fuerte
3. Validar correo
4. **Billing**: agregar tarjeta de crédito o débito (o Paysafecard). Hetzner puede pedir verificación de identidad con DNI/pasaporte si detecta fraude; responder al mail si llega.
5. Esperar aprobación (usualmente < 30 min, a veces inmediato)

### 2. SSH key en Hetzner (5 min)

Tu PC con Windows ya tiene Git Bash. En Git Bash:

```bash
# Generar SSH key si no tenés
ssh-keygen -t ed25519 -f ~/.ssh/upla_hetzner -C "jaime@upla-admision"
# ↑ no le pongas passphrase para simplificar (o sí si preferís seguridad extra)
```

Copiar el contenido de la clave pública:

```bash
cat ~/.ssh/upla_hetzner.pub
```

Pegarlo en **Hetzner Cloud Console** → **Security** → **SSH Keys** → **Add SSH Key**.

### 3. Crear el VPS (5 min)

En Hetzner Cloud Console:
1. **Projects** → crear uno nuevo: `upla-admision-ai`
2. **Add Server**:
   - **Location**: Helsinki (HEL1) o Nuremberg (NBG1) — misma latencia a Perú
   - **Image**: Ubuntu 24.04
   - **Type**: **CX22** (€4.15/mes, 2 vCPU AMD, 4 GB RAM, 40 GB SSD) — suficiente con Claude Haiku. Si vas a correr Ollama local, CCX33 o superior.
   - **Networking**: solo IPv4 público (IPv6 si quieres)
   - **SSH Keys**: marcá la que agregaste arriba
   - **Name**: `upla-admision-prod`
3. **Create & Buy Now** → anotá el IP público (formato `195.201.XX.XX`).

### 4. DuckDNS (5 min)

1. Ir a <https://www.duckdns.org/> → **Sign in with GitHub/Google** (lo que prefieras)
2. En el campo **sub domain**, poner algo como `upla-admision` → **add domain**
3. En la columna **current ip**, poner el IP del VPS → **update ip**
4. Anotá tu **token** (arriba de la página) — lo vas a necesitar si querés auto-renovar el IP

Tu URL pública será: `https://upla-admision.duckdns.org`

### 5. API Key de Anthropic (10 min)

1. Ir a <https://console.anthropic.com/> → Sign up (si no tenés cuenta)
2. En el dashboard, **Settings** → **Billing** → agregar tarjeta + mínimo $5 USD de crédito prepagado
3. **Settings** → **API Keys** → **Create Key** → nombrá `upla-prod`
4. Copiar la key (formato `sk-ant-api03-...`) y guardarla en tu gestor de contraseñas. **La ves una sola vez.**

### 6. Password de PostgreSQL

En Git Bash:

```bash
openssl rand -base64 32
```

Guardá ese string.

---

## Deploy (en el VPS)

### Paso 1 — Conectarse por SSH

```bash
ssh -i ~/.ssh/upla_hetzner root@TU_IP_VPS
```

Si da `Host key verification failed`, es normal la primera vez: aceptá con `yes`.

### Paso 2 — Provisión del servidor

```bash
# Descargar el script de provisión
curl -fsSL https://raw.githubusercontent.com/JaimeHuaytallaPariona/upla-admision-ai/feature/deploy-hetzner-v0.6.0/deploy/provision.sh -o /root/provision.sh
chmod +x /root/provision.sh
/root/provision.sh
```

El script instala Docker, Docker Compose, Caddy, UFW (firewall), fail2ban, y crea el usuario `upla`. Tarda ~5 min.

### Paso 3 — Reconectar como usuario `upla` y clonar el repo

```bash
# Salir del root
exit

# Reconectar como upla (misma SSH key, la copió provision.sh)
ssh -i ~/.ssh/upla_hetzner upla@TU_IP_VPS

# Clonar repo (rama del deploy)
git clone -b feature/deploy-hetzner-v0.6.0 https://github.com/JaimeHuaytallaPariona/upla-admision-ai.git ~/app
cd ~/app
```

### Paso 4 — Configurar `.env.prod`

```bash
cp deploy/.env.prod.example .env.prod
nano .env.prod
```

Rellenar:
- `DOMAIN=upla-admision.duckdns.org` (el que reservaste)
- `POSTGRES_PASSWORD=` el string de `openssl rand -base64 32`
- `ANTHROPIC_API_KEY=sk-ant-api03-...` (la key de Anthropic)
- `GRAFANA_ADMIN_PASSWORD=` otro password fuerte

Guardar con `Ctrl+O`, `Enter`, `Ctrl+X`.

### Paso 5 — Configurar Caddy

```bash
# Copiar Caddyfile con tu dominio substituido
DOMAIN_VAL=$(grep '^DOMAIN=' .env.prod | cut -d= -f2)
sudo cp deploy/Caddyfile /etc/caddy/Caddyfile
sudo sed -i "s/{DOMAIN}/${DOMAIN_VAL}/g" /etc/caddy/Caddyfile
sudo systemctl reload caddy

# Verificar que Caddy arrancó sin errores
sudo systemctl status caddy --no-pager -l | head -20
```

Si hay error, mirar logs: `sudo journalctl -u caddy --no-pager -n 30`.

### Paso 6 — Levantar los contenedores

```bash
cd ~/app
docker compose \
    -f docker-compose.yml \
    -f deploy/docker-compose.prod.yml \
    --env-file .env.prod \
    up -d --build
```

Primer build tarda ~5 min (descarga images Python, Node, Postgres + npm install + next build).

### Paso 7 — Ingestar el RAG

```bash
docker compose exec api python /rag-kb/scripts/ingest.py --all --store pgvector --provider local
```

Debería indexar reglamento + modalidades + canales + cronograma (varias decenas de chunks).

### Paso 8 — Verificar que todo responde

```bash
# Health del API
curl -s https://$(grep '^DOMAIN=' .env.prod | cut -d= -f2)/api/v1/health | jq .

# Landing del Web
curl -sI https://$(grep '^DOMAIN=' .env.prod | cut -d= -f2) | head -5
```

Si ambos responden 200 OK, **ya está arriba**.

---

## Probar desde el móvil

1. Abrir Chrome móvil en la URL `https://upla-admision.duckdns.org` (o la tuya)
2. Debería cargar la landing con certificado HTTPS válido (candado verde)
3. Tocar **Instalar app** → agregar a pantalla de inicio
4. Abrir la PWA instalada
5. Mandar al chat: `¿Cuándo es el examen?`
6. **Esperar 2-3 segundos** (Claude Haiku es rápido) → respuesta con fecha correcta

---

## Deploys siguientes

Para cada cambio nuevo (nueva versión, fix, feature):

```bash
ssh -i ~/.ssh/upla_hetzner upla@TU_IP_VPS
cd ~/app
./deploy/deploy.sh
```

El script hace `git pull` + rebuild + healthcheck. Si cambiaste chunks del RAG, agregá `REINGEST=1 ./deploy/deploy.sh`.

---

## Troubleshooting

### Certificado HTTPS no se genera

```bash
sudo journalctl -u caddy -n 50
```

Causas comunes: DNS de DuckDNS no propagó aún (esperar 2-5 min), o el firewall bloquea puerto 80 (Let's Encrypt lo usa para validar).

### El chat responde "network error"

```bash
docker compose logs api --tail 50
docker compose logs web --tail 30
```

Verificar que `ANTHROPIC_API_KEY` esté bien en `.env.prod` y el contenedor se haya recreado tras cambiarlo.

### Grafana sin acceso público (correcto)

Para ver Grafana localmente desde tu PC:
```bash
ssh -i ~/.ssh/upla_hetzner -L 3001:localhost:3001 upla@TU_IP_VPS
# Dejar la sesión abierta, abrir en el navegador: http://localhost:3001
```

### Subir a producción el domain institucional cuando llegue

1. Actualizar `DOMAIN=admision-ai.upla.edu.pe` en `.env.prod`
2. Pedir al equipo de Sistemas UPLA que agregue un registro A apuntando al IP del VPS
3. `./deploy/deploy.sh` para que Caddy renueve el cert con el nuevo dominio

---

## Seguridad adicional (post-deploy)

Después del primer deploy exitoso:

### Deshabilitar login root por SSH

```bash
sudo nano /etc/ssh/sshd_config
# Cambiar: PermitRootLogin no
sudo systemctl reload ssh
```

Verificá primero que podés entrar como `upla` antes de hacer esto.

### Backups automáticos de Postgres

```bash
# Crontab de root: backup diario a las 03:00, rota a 7 días
sudo crontab -e
# Agregar:
# 0 3 * * * docker compose -f /home/upla/app/docker-compose.yml exec -T postgres pg_dump -U upla upla_admision | gzip > /var/backups/upla-$(date +\%F).sql.gz && find /var/backups/upla-*.sql.gz -mtime +7 -delete
```

---

## Costo mensual estimado (piloto enero-marzo 2027)

| Componente | Costo/mes |
|-----------|-----------|
| Hetzner CX22 (2 vCPU, 4GB RAM, 40GB SSD) | €4.15 |
| DuckDNS | €0 (gratis) |
| Claude Haiku API (~2000 postulantes × 10 preguntas) | ~$5-10 USD |
| **Total** | **~€9-14/mes** |

Durante el piloto puede subir si hay más tráfico; Anthropic cobra por tokens reales, no por quota fija.

---

## Lecciones aprendidas del primer despliegue (16-dic-2026)

Resueltos durante el primer deploy, documentados para futuros:

1. **POSTGRES_PASSWORD debe ser URL-safe.** `openssl rand -base64 32` incluye `/`, `+`, `=` que rompen el parseo de `DATABASE_URL`. Usar `openssl rand -hex 24` (48 chars hex).
2. **No usar `!reset` de Docker Compose en el override.** Vacía la lista de ports pero no agrega las nuevas entradas (bug de interpretación). Mejor: dejar que ports del base bindeen en `0.0.0.0` y proteger con UFW (que ya bloquea todo menos 22/80/443). Postgres/API/web quedan escuchando en 0.0.0.0 pero inalcanzables desde internet.
3. **Variables del `.env.prod` requieren `set -a; source .env.prod; set +a`** antes del `docker compose up` para que la interpolación `${VAR}` funcione en los compose files. `--env-file` solo las pasa al container, no al evaluador de compose.
4. **Bootstrap del api carga embeddings en memoria.** Si `kb_chunks` está vacía al primer arranque, intenta ingerir ~250 chunks + generar embeddings con fastembed en RAM — pico de 1.5+ GB que mata al api en CPX12 (2 GB). Pre-ingestar con `docker compose run --rm api python /rag-kb/scripts/ingest.py --all` ANTES de levantar el servicio uvicorn evita el OOM.
5. **Caddy debe traducir `/api/*` → `/api/v1/*`** porque el backend FastAPI monta sus rutas bajo `/api/v1/*` pero el bundle del frontend (que corre en el browser detrás de Caddy) hace fetch a `/api/*` relativo. Dos handles en el Caddyfile: el primero `/api/v1/*` passthrough directo, el segundo `/api/*` con `uri replace /api /api/v1 1`.
6. **Swap de 2 GB es imprescindible en CPX12.** Fastembed al cargar BAAI/bge-small-en-v1.5 hace picos de memoria. `fallocate -l 2G /swapfile && mkswap /swapfile && swapon /swapfile` + agregar a `/etc/fstab`. SIN swap, `mem_limit` de Docker mata el proceso antes de que el kernel use swap.
7. **Volumen de Postgres se llama `postgres_data`, no `pgdata`.** Si el password del `.env.prod` cambia tras el primer arranque, hay que borrar el volume real (`docker volume rm upla-admision-ai_postgres_data`) o hacer `ALTER USER upla WITH PASSWORD '...'` desde dentro del container usando la trust-auth local.

Si tenés uno de estos síntomas, salteá los pasos de diagnóstico; el fix suele ser aplicar directamente la receta correspondiente.
