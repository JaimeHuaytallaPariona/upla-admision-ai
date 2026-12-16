#!/usr/bin/env bash
# UPLA Admisión AI — Script de deploy de actualización
# Corre en el VPS como usuario 'upla', dentro de ~/app
# Para cada nueva versión: pull + rebuild + restart + healthcheck

set -euo pipefail

cd "$(dirname "$0")/.."

echo ">>> Deploy iniciado en $(date '+%Y-%m-%d %H:%M:%S')"

# 1) Traer cambios del repo
echo ">>> Git pull…"
git pull --ff-only

# 2) Validar .env.prod existe
if [ ! -f .env.prod ]; then
    echo "ERROR: falta .env.prod — copiar deploy/.env.prod.example y editarlo primero"
    exit 1
fi

# 3) Validar que el dominio del Caddyfile coincide con DOMAIN del .env.prod
DOMAIN_ENV=$(grep '^DOMAIN=' .env.prod | cut -d= -f2)
if ! grep -q "^${DOMAIN_ENV} {" /etc/caddy/Caddyfile 2>/dev/null; then
    echo "WARN: /etc/caddy/Caddyfile no parece tener el dominio '$DOMAIN_ENV' aplicado."
    echo "      Si cambiaste DOMAIN, actualizá Caddyfile con:"
    echo "        sudo cp deploy/Caddyfile /etc/caddy/Caddyfile"
    echo "        sudo sed -i \"s/{DOMAIN}/\$DOMAIN_ENV/g\" /etc/caddy/Caddyfile"
    echo "        sudo systemctl reload caddy"
fi

# 4) Rebuild + up (compose detecta cambios por hash de contexto)
echo ">>> Rebuilding containers…"
docker compose \
    -f docker-compose.yml \
    -f deploy/docker-compose.prod.yml \
    --env-file .env.prod \
    up -d --build --remove-orphans

# 5) Limpiar imágenes viejas (no afecta volúmenes de datos)
echo ">>> Limpieza de imágenes huérfanas…"
docker image prune -f

# 6) Healthcheck con retry
echo ">>> Verificando salud del API…"
for i in {1..10}; do
    if curl -sf "http://localhost:8000/api/v1/health" > /dev/null; then
        echo "    ✓ API responde 200 OK"
        break
    fi
    if [ $i -eq 10 ]; then
        echo "    ✗ API no responde tras 10 intentos. Ver logs:"
        echo "      docker compose logs api --tail 50"
        exit 1
    fi
    echo "    esperando api (intento $i/10)…"
    sleep 3
done

# 7) Healthcheck del front
echo ">>> Verificando salud del Web…"
if curl -sf "http://localhost:3000" > /dev/null; then
    echo "    ✓ Web responde 200 OK"
else
    echo "    ✗ Web no responde. Ver logs:"
    echo "      docker compose logs web --tail 50"
    exit 1
fi

# 8) Si es el primer deploy o cambió algún .jsonl del RAG, reingestar
if [ "${REINGEST:-0}" = "1" ]; then
    echo ">>> Reingestando RAG (todos los jsonl)…"
    docker compose exec -T api python /rag-kb/scripts/ingest.py --all --store pgvector --provider local
fi

echo ""
echo "===================================================================="
echo "✓ Deploy completado en $(date '+%Y-%m-%d %H:%M:%S')"
echo "  URL pública: https://$DOMAIN_ENV"
echo "  Ver logs:    docker compose logs -f api web"
echo "===================================================================="
