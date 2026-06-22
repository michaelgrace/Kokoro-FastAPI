#!/bin/sh
set -eu

export HOME="${HOME:-/data}"
export CONTAINER_USE_CONFIG_DIR="${CONTAINER_USE_CONFIG_DIR:-/data/container-use}"
export REPO_ROOT="${REPO_ROOT:-/workspace/monorepo-0}"

mkdir -p "$HOME" "$CONTAINER_USE_CONFIG_DIR"

git config --global --add safe.directory "$REPO_ROOT" || true

exec supergateway \
  --stdio "/usr/local/bin/container-use stdio" \
  --outputTransport streamableHttp \
  --stateful \
  --port "${SUPERGATEWAY_PORT:-8000}" \
  --streamableHttpPath "${SUPERGATEWAY_STREAMABLE_HTTP_PATH:-/mcp}" \
  --healthEndpoint "${SUPERGATEWAY_HEALTH_ENDPOINT:-/healthz}" \
  --logLevel "${SUPERGATEWAY_LOG_LEVEL:-info}"