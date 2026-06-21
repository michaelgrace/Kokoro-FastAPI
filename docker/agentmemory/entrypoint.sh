#!/bin/sh
set -eu

DATA_DIR="${AGENTMEMORY_DATA_DIR:-/data}"
HMAC_FILE="${AGENTMEMORY_HMAC_FILE:-$DATA_DIR/.hmac}"

mkdir -p "$DATA_DIR"

if [ ! -s "$HMAC_FILE" ]; then
  umask 077
  openssl rand -hex 32 > "$HMAC_FILE"
  echo "agentmemory: generated persistent HMAC secret at $HMAC_FILE"
fi

export HOME="$DATA_DIR"
export AGENTMEMORY_SECRET="$(cat "$HMAC_FILE")"

socat TCP-LISTEN:3914,fork,bind=0.0.0.0 TCP:127.0.0.1:3913 &

exec agentmemory "$@"