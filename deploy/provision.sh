#!/usr/bin/env bash
# UPLA Admisión AI — Script de provisión inicial del VPS
# Corre UNA VEZ al dar de alta un servidor Ubuntu 22.04/24.04 LTS limpio.
# Idempotente: se puede re-correr sin romper nada.
#
# Uso:
#   1) En tu PC, sube este archivo al VPS:
#        scp deploy/provision.sh root@TU_IP_VPS:/root/
#   2) Conectate por SSH:
#        ssh root@TU_IP_VPS
#   3) Ejecutalo:
#        chmod +x /root/provision.sh && /root/provision.sh

set -euo pipefail

echo ">>> [1/7] Actualizando paquetes del sistema…"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get upgrade -y -qq
apt-get install -y -qq \
    ca-certificates curl gnupg lsb-release \
    git ufw fail2ban htop jq unzip

echo ">>> [2/7] Instalando Docker + Compose…"
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" \
    > /etc/apt/sources.list.d/docker.list
apt-get update -qq
apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker

echo ">>> [3/7] Instalando Caddy (reverse proxy con HTTPS automático)…"
apt-get install -y -qq debian-keyring debian-archive-keyring apt-transport-https
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
apt-get update -qq
apt-get install -y -qq caddy
systemctl enable caddy

echo ">>> [4/7] Configurando firewall (UFW)…"
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp comment 'SSH'
ufw allow 80/tcp comment 'HTTP (Caddy - redirect to HTTPS)'
ufw allow 443/tcp comment 'HTTPS (Caddy)'
ufw --force enable
ufw status verbose

echo ">>> [5/7] Endureciendo fail2ban (protección SSH)…"
cat > /etc/fail2ban/jail.local <<'JAIL'
[DEFAULT]
bantime = 1h
findtime = 10m
maxretry = 5

[sshd]
enabled = true
JAIL
systemctl enable --now fail2ban

echo ">>> [6/7] Creando usuario no-root 'upla' para ejecutar la app…"
if ! id -u upla >/dev/null 2>&1; then
    adduser --disabled-password --gecos "" upla
    usermod -aG docker upla
    # Copiar las SSH keys autorizadas del root al nuevo usuario
    mkdir -p /home/upla/.ssh
    cp /root/.ssh/authorized_keys /home/upla/.ssh/authorized_keys 2>/dev/null || true
    chown -R upla:upla /home/upla/.ssh
    chmod 700 /home/upla/.ssh
    chmod 600 /home/upla/.ssh/authorized_keys 2>/dev/null || true
    echo "    Usuario 'upla' creado. Después del primer deploy, deshabilitá el login root."
fi

echo ">>> [7/7] Preparando directorios para Caddy y logs…"
mkdir -p /var/log/caddy
chown caddy:caddy /var/log/caddy || true

echo ""
echo "===================================================================="
echo "✓ Provisión completada. Siguientes pasos (como usuario 'upla'):"
echo "===================================================================="
echo "  1) ssh upla@TU_IP_VPS"
echo "  2) git clone https://github.com/JaimeHuaytallaPariona/upla-admision-ai.git ~/app"
echo "  3) cd ~/app"
echo "  4) cp deploy/.env.prod.example .env.prod"
echo "  5) nano .env.prod   # rellenar valores reales"
echo "  6) sudo cp deploy/Caddyfile /etc/caddy/Caddyfile"
echo "  7) sudo sed -i \"s/{DOMAIN}/\$(grep '^DOMAIN=' .env.prod | cut -d= -f2)/g\" /etc/caddy/Caddyfile"
echo "  8) sudo systemctl reload caddy"
echo "  9) docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml --env-file .env.prod up -d --build"
echo " 10) Verificar: curl https://\$(grep '^DOMAIN=' .env.prod | cut -d= -f2)/api/v1/health"
echo ""
echo "Tu URL pública será: https://<tu-dominio>"
echo "===================================================================="
