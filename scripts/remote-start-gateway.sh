#!/usr/bin/env bash
set -euo pipefail

# Host nginx front
cp /opt/edumind/deploy/nginx/edumind.conf /etc/nginx/conf.d/edumind.conf
rm -f /etc/nginx/conf.d/moyun.conf
nginx -t
systemctl reload nginx
echo "==> host nginx ok"

# Gateway env
if [[ ! -f /opt/edumind/deploy/.env.gateway ]]; then
  cp /opt/edumind/deploy/env.gateway.example /opt/edumind/deploy/.env.gateway
  CK=$(openssl rand -hex 16)
  sed -i "s/change-me-client-key/${CK}/" /opt/edumind/deploy/.env.gateway
  echo "CLIENT_KEY=${CK}"
  echo "${CK}" > /opt/edumind/deploy/.client-key.txt
  chmod 600 /opt/edumind/deploy/.client-key.txt
else
  echo "gateway env exists"
fi

export DIFY_NETWORK=docker_default
cd /opt/edumind
docker compose -f deploy/docker-compose.gateway.yml --env-file deploy/.env.gateway up -d --build

sleep 5
echo "==> gateway health"
curl -sS --max-time 10 http://127.0.0.1:8088/api/v1/health || true
echo
echo "==> public via host nginx"
curl -sS --max-time 10 http://127.0.0.1/api/v1/health || true
echo
echo "==> dify install"
curl -sS -o /dev/null -w 'public_root:%{http_code} redirect:%{redirect_url}\n' --max-time 15 http://127.0.0.1/ || true
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}' | head -30
free -h
