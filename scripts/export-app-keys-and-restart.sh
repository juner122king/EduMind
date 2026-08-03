#!/usr/bin/env bash
set -euo pipefail

# Fetch app tokens from Dify DB and update gateway env, then restart gateway.
MATH_APP=8e3935e9-ae77-432a-8740-600d1515c9d3
CN_APP=4970b360-78bc-4c31-8aae-12d5e9e4417d
ENV_FILE=/opt/edumind/deploy/.env.gateway

MATH_KEY=$(docker exec docker-db_postgres-1 psql -U postgres -d dify -Atc \
  "SELECT token FROM api_tokens WHERE app_id='${MATH_APP}' AND type='app' ORDER BY created_at DESC LIMIT 1;")
CN_KEY=$(docker exec docker-db_postgres-1 psql -U postgres -d dify -Atc \
  "SELECT token FROM api_tokens WHERE app_id='${CN_APP}' AND type='app' ORDER BY created_at DESC LIMIT 1;")

if [[ -z "${MATH_KEY}" || -z "${CN_KEY}" ]]; then
  echo "missing app keys math='${MATH_KEY}' cn='${CN_KEY}'"
  exit 1
fi

CLIENT_KEY="change-me-client-key"
if [[ -f "${ENV_FILE}" ]]; then
  OLD=$(grep '^EDUMIND_CLIENT_API_KEYS=' "${ENV_FILE}" | head -1 | cut -d= -f2- || true)
  if [[ -n "${OLD}" ]]; then CLIENT_KEY="${OLD}"; fi
fi
if [[ -f /opt/edumind/deploy/.client-key.txt ]]; then
  CLIENT_KEY=$(cat /opt/edumind/deploy/.client-key.txt | tr -d '\r\n')
fi

umask 077
cat > "${ENV_FILE}" <<EOF
# EduMind Gateway — provisioned $(date -Iseconds)
EDUMIND_CLIENT_API_KEYS=${CLIENT_KEY}
DIFY_API_BASE=http://api:5001/v1
DIFY_APP_KEY_MATH=${MATH_KEY}
DIFY_APP_KEY_CHINESE=${CN_KEY}
CORS_ORIGINS=*
REQUEST_TIMEOUT_SECONDS=180
GATEWAY_PORT=8088
EOF
chmod 600 "${ENV_FILE}"

echo "wrote ${ENV_FILE}"
echo "MATH_KEY=${MATH_KEY}"
echo "CN_KEY=${CN_KEY}"
echo "CLIENT_KEY=${CLIENT_KEY}"

cd /opt/edumind
export DIFY_NETWORK=docker_default
docker compose -f deploy/docker-compose.gateway.yml --env-file deploy/.env.gateway up -d --force-recreate
sleep 4
curl -sS --max-time 10 http://127.0.0.1:8088/api/v1/health || true
echo
curl -sS --max-time 10 -H "Authorization: Bearer ${CLIENT_KEY}" http://127.0.0.1:8088/api/v1/subjects || true
echo
