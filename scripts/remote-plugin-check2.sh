#!/usr/bin/env bash
set -uo pipefail
echo "== cwd =="
ls -lb /opt/edumind/dify/docker/volumes/plugin_daemon/cwd/langgenius 2>/dev/null | head -30
echo "== plugin =="
ls -lb /opt/edumind/dify/docker/volumes/plugin_daemon/plugin/langgenius 2>/dev/null | head -30
echo "== packages =="
ls -lb /opt/edumind/dify/docker/volumes/plugin_daemon/plugin_packages/langgenius 2>/dev/null | head -30
echo "== db =="
docker exec docker-db_postgres-1 psql -U postgres -d dify -Atc \
  "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND (table_name ILIKE '%plugin%' OR table_name ILIKE '%install%') ORDER BY 1;"
echo "== plugin daemon logs =="
docker logs docker-plugin_daemon-1 2>&1 | tail -30
