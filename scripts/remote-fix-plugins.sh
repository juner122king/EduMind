#!/usr/bin/env bash
set -euo pipefail

echo "==> plugin volume tree"
find /opt/edumind/dify/docker/volumes/plugin_daemon -maxdepth 4 -type d 2>/dev/null | head -60

echo "==> sample package names"
ls -lb /opt/edumind/dify/docker/volumes/plugin_daemon/plugin/langgenius 2>/dev/null | head -20 || true
ls -lb /opt/edumind/dify/docker/volumes/plugin_daemon/plugin_packages/langgenius 2>/dev/null | head -20 || true
ls -lb /opt/edumind/dify/docker/volumes/plugin_daemon/cwd/langgenius 2>/dev/null | head -20 || true

echo "==> plugin daemon env / install method"
docker exec docker-plugin_daemon-1 env | grep -iE 'PLUGIN|STORAGE|MARKET' || true

echo "==> try marketplace install via plugin daemon API"
# common internal endpoint
curl -sS --max-time 5 http://127.0.0.1:5003/health || true
echo
curl -sS --max-time 5 http://127.0.0.1:5003/plugin/management/list 2>&1 | head -c 500 || true
echo

echo "==> db plugin tables"
docker exec docker-db_postgres-1 psql -U postgres -d dify -c \
  "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_name ILIKE '%plugin%';"

docker exec docker-db_postgres-1 psql -U postgres -d dify -c \
  "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_name ILIKE '%install%';"
