#!/usr/bin/env bash
# Fix and launch SiliconFlow plugin on low-memory host.
set -euo pipefail

CWD="/opt/edumind/dify/docker/volumes/plugin_daemon/cwd/langgenius"
SF_DIR=$(ls -d ${CWD}/siliconflow-*@* 2>/dev/null | head -1)
if [[ -z "${SF_DIR}" ]]; then
  echo "siliconflow cwd not found"
  exit 1
fi
echo "SF_DIR=${SF_DIR}"

# Ensure package files with real colon exist for openai + siliconflow only
PKG_ROOT="/opt/edumind/dify/docker/volumes/plugin_daemon/plugin_packages/langgenius"
PLUGIN_ROOT="/opt/edumind/dify/docker/volumes/plugin_daemon/plugin/langgenius"

# Install python deps with Aliyun pypi mirror inside a temporary container sharing the volume
echo "==> pre-install plugin deps (uv/pip via docker)"
docker run --rm \
  -v "${SF_DIR}:/work" \
  -w /work \
  -e UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ \
  -e PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ \
  python:3.12-slim bash -lc '
    set -e
    pip install -U pip uv -q
    if [ -f requirements.txt ]; then
      uv pip install --system -r requirements.txt || pip install -r requirements.txt
    fi
    if [ -f pyproject.toml ]; then
      uv pip install --system . || true
    fi
    # common runtime deps for dify plugins
    uv pip install --system "dify-plugin>=0.9.0" httpx openai pyyaml pydantic pydantic-settings 2>/dev/null || \
      pip install "dify-plugin>=0.9.0" httpx openai pyyaml pydantic pydantic-settings
    python -c "import dify_plugin,httpx,openai; print(\"deps ok\")"
  '

# Also prepare openai_api_compatible if present
OAI_DIR=$(ls -d ${CWD}/openai_api_compatible-*@* 2>/dev/null | head -1 || true)
if [[ -n "${OAI_DIR}" ]]; then
  echo "OAI_DIR=${OAI_DIR}"
  docker run --rm -v "${OAI_DIR}:/work" -w /work \
    -e UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ \
    python:3.12-slim bash -lc '
      pip install -U pip uv -q
      uv pip install --system "dify-plugin>=0.9.0" httpx openai pyyaml pydantic pydantic-settings || \
        pip install "dify-plugin>=0.9.0" httpx openai pyyaml pydantic pydantic-settings
      python -c "import dify_plugin; print(\"oai deps ok\")"
    ' || true
fi

echo "==> restart plugin_daemon"
cd /opt/edumind/dify/docker
docker compose restart plugin_daemon
sleep 15
docker logs docker-plugin_daemon-1 2>&1 | tail -50
