#!/usr/bin/env bash
# EduMind: bootstrap official Dify docker stack
# Usage:
#   ./scripts/bootstrap-dify.sh
#   ./scripts/bootstrap-dify.sh --start
#   DIFY_VERSION=1.0.0 ./scripts/bootstrap-dify.sh

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIFY_VERSION="${DIFY_VERSION:-main}"
DIFY_DIR="${REPO_ROOT}/dify"
DOCKER_DIR="${DIFY_DIR}/docker"
START=0

for arg in "$@"; do
  case "$arg" in
    --start) START=1 ;;
  esac
done

echo "==> EduMind Dify bootstrap"
echo "    Repo: ${REPO_ROOT}"
echo "    Target: ${DIFY_DIR} (ref: ${DIFY_VERSION})"

if ! command -v docker >/dev/null 2>&1; then
  echo "未检测到 docker，请先安装 Docker。" >&2
  exit 1
fi

if [[ ! -d "${DIFY_DIR}" ]]; then
  echo "==> Cloning langgenius/dify ..."
  if ! git clone --depth 1 --branch "${DIFY_VERSION}" https://github.com/langgenius/dify.git "${DIFY_DIR}"; then
    git clone --depth 1 https://github.com/langgenius/dify.git "${DIFY_DIR}"
    git -C "${DIFY_DIR}" fetch --depth 1 origin "${DIFY_VERSION}" || true
    git -C "${DIFY_DIR}" checkout "${DIFY_VERSION}" || true
  fi
  echo "${DIFY_VERSION}" > "${REPO_ROOT}/.dify-version"
else
  echo "==> 已存在 dify/ ，跳过 clone。"
fi

if [[ ! -d "${DOCKER_DIR}" ]]; then
  echo "未找到 ${DOCKER_DIR}" >&2
  exit 1
fi

if [[ ! -f "${DOCKER_DIR}/.env" ]]; then
  cp "${DOCKER_DIR}/.env.example" "${DOCKER_DIR}/.env"
  echo "==> 已生成 dify/docker/.env ，请修改 SECRET_KEY 等。"
fi

echo ""
echo "下一步："
echo "  1. 编辑 dify/docker/.env"
echo "  2. cd dify/docker && docker compose up -d"
echo "  3. 打开 http://localhost 初始化管理员"
echo "  4. 按 scripts/setup-checklist.md 导入 knowledge/"
echo "详见 docs/deploy-dify.md"
echo ""

if [[ "${START}" -eq 1 ]]; then
  echo "==> docker compose up -d ..."
  (cd "${DOCKER_DIR}" && docker compose up -d)
  echo "==> 已启动。日志: cd dify/docker && docker compose logs -f"
fi
