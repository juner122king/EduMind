#!/usr/bin/env bash
# Wait for image pull, then start Dify + gateway + nginx.
set -euo pipefail

echo "==> Waiting for pull script / docker pull to finish..."
while pgrep -f remote-pull-images.sh >/dev/null 2>&1 || pgrep -af 'docker pull' | grep -v 'pgrep\|bash -c' >/dev/null 2>&1; do
  echo "[$(date +%H:%M:%S)] still pulling..."
  docker images --format '{{.Repository}}:{{.Tag}}\t{{.Size}}' | head -20 || true
  sleep 20
done

echo "==> Pull finished. Images:"
docker images

cd /opt/edumind/dify/docker
echo "==> docker compose up -d"
docker compose up -d

echo "==> Waiting for services..."
sleep 15
docker compose ps

# network name for gateway
NET=$(docker network ls --format '{{.Name}}' | grep -E 'docker_default|dify' | head -1 || true)
echo "Dify network: ${NET:-unknown}"

# nginx
if [[ -f /opt/edumind/deploy/nginx/edumind.conf ]]; then
  cp /opt/edumind/deploy/nginx/edumind.conf /etc/nginx/conf.d/edumind.conf
  rm -f /etc/nginx/conf.d/moyun.conf
  nginx -t && systemctl reload nginx
  echo "==> nginx reloaded"
fi

# gateway (may fail if app keys empty — still start for health)
if [[ ! -f /opt/edumind/deploy/.env.gateway ]]; then
  cp /opt/edumind/deploy/env.gateway.example /opt/edumind/deploy/.env.gateway
  # generate a client key
  CK=$(openssl rand -hex 16)
  sed -i "s/change-me-client-key/${CK}/" /opt/edumind/deploy/.env.gateway
  echo "Client key written to deploy/.env.gateway: ${CK}"
fi

export DIFY_NETWORK="${NET:-docker_default}"
cd /opt/edumind
if docker network inspect "${DIFY_NETWORK}" >/dev/null 2>&1; then
  docker compose -f deploy/docker-compose.gateway.yml --env-file deploy/.env.gateway up -d --build || true
else
  echo "WARN: network ${DIFY_NETWORK} missing; gateway skipped until Dify is up"
fi

echo "==> Smoke"
curl -sS --max-time 10 http://127.0.0.1:8080/ | head -c 200 || true
echo
curl -sS --max-time 10 http://127.0.0.1:8088/api/v1/health || true
echo
curl -sS --max-time 10 http://127.0.0.1/api/v1/health || true
echo
free -h
docker stats --no-stream || true
