#!/usr/bin/env bash
set -euo pipefail
echo "=== processes ==="
pgrep -af 'docker pull|remote-pull|remote-wait' || echo none
echo "=== images ==="
docker images --format 'table {{.Repository}}\t{{.Tag}}\t{{.Size}}'
echo "=== compose ==="
cd /opt/edumind/dify/docker 2>/dev/null && docker compose ps || true
echo "=== free ==="
free -h
df -h /
echo "=== up log tail ==="
tail -30 /tmp/edumind-up.log 2>/dev/null || true
