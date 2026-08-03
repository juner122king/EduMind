#!/usr/bin/env bash
# Pull Dify images via China-friendly mirror and retag to original names.
set -euo pipefail

MIRROR="${MIRROR:-docker.m.daocloud.io}"

pull_tag() {
  local src="$1"
  echo "==== pulling ${src} via ${MIRROR} ===="
  if docker image inspect "${src}" >/dev/null 2>&1; then
    echo "already have ${src}"
    return 0
  fi
  docker pull "${MIRROR}/${src}"
  docker tag "${MIRROR}/${src}" "${src}"
  docker rmi "${MIRROR}/${src}" >/dev/null 2>&1 || true
}

IMAGES=(
  langgenius/dify-api:1.16.0
  langgenius/dify-web:1.16.0
  langgenius/dify-plugin-daemon:0.6.3-local
  langgenius/dify-sandbox:0.2.15
  langgenius/dify-agent-backend:1.16.0
  langgenius/dify-agent-local-sandbox:1.16.0
  postgres:15-alpine
  redis:6-alpine
  semitechnologies/weaviate:1.27.0
  nginx:latest
  busybox:latest
  ubuntu/squid:latest
)

fail=0
for img in "${IMAGES[@]}"; do
  if ! pull_tag "${img}"; then
    echo "FAILED ${img}"
    fail=$((fail + 1))
  fi
done

echo "==== done fails=${fail} ===="
docker images
exit "${fail}"
