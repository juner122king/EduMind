#!/usr/bin/env bash
# Deploy EduMind assets + gateway to pas-hy from a Linux/macOS/WSL shell with ssh/rsync.
# Windows: run via Git Bash / WSL, or use scripts/deploy-pas-hy.ps1
#
# Usage:
#   ./scripts/deploy-pas-hy.sh
#   ./scripts/deploy-pas-hy.sh --bootstrap   # first time: remote-bootstrap + sync
#   SSH_HOST=pas-hy REMOTE_DIR=/opt/edumind ./scripts/deploy-pas-hy.sh

set -euo pipefail

SSH_HOST="${SSH_HOST:-pas-hy}"
REMOTE_DIR="${REMOTE_DIR:-/opt/edumind}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DO_BOOTSTRAP=0

for arg in "$@"; do
  case "$arg" in
    --bootstrap) DO_BOOTSTRAP=1 ;;
  esac
done

echo "==> Deploy EduMind -> ${SSH_HOST}:${REMOTE_DIR}"
echo "    Source: ${REPO_ROOT}"

if [[ "${DO_BOOTSTRAP}" -eq 1 ]]; then
  echo "==> Remote bootstrap"
  scp "${REPO_ROOT}/scripts/remote-bootstrap.sh" "${SSH_HOST}:/tmp/edumind-remote-bootstrap.sh"
  ssh "${SSH_HOST}" "bash /tmp/edumind-remote-bootstrap.sh"
fi

echo "==> rsync (exclude dify runtime, caches, venv)"
RSYNC_EXCLUDES=(
  --exclude '.git/'
  --exclude '.cache/'
  --exclude 'dify/'
  --exclude '.venv/'
  --exclude '**/__pycache__/'
  --exclude 'node_modules/'
  --exclude '.env'
  --exclude 'deploy/.env.gateway'
  --exclude '*.pem'
)

rsync -az --delete \
  "${RSYNC_EXCLUDES[@]}" \
  "${REPO_ROOT}/" \
  "${SSH_HOST}:${REMOTE_DIR}/"

echo "==> Ensure remote dirs"
ssh "${SSH_HOST}" "mkdir -p ${REMOTE_DIR}/dify ${REMOTE_DIR}/deploy"

echo "==> Done sync. On server:"
echo "  1. Bootstrap Dify if needed (clone + .env)"
echo "  2. docker compose up -d in dify/docker"
echo "  3. Fill deploy/.env.gateway with App API keys"
echo "  4. docker compose -f deploy/docker-compose.gateway.yml up -d --build"
echo "  5. Install nginx conf from deploy/nginx/edumind.conf"
echo "See docs/deploy-pas-hy.md"
