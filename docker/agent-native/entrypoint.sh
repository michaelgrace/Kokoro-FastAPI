#!/usr/bin/env bash
set -euo pipefail

APP_NAME="${AGENT_NATIVE_APP_NAME:-agent-native-app}"
TEMPLATE="${AGENT_NATIVE_TEMPLATE:-chat}"
CORE_VERSION="${AGENT_NATIVE_CORE_VERSION:-0.66.2}"
APP_PORT="${AGENT_NATIVE_PORT:-3000}"

cd /workspace

if [ ! -f "/workspace/${APP_NAME}/package.json" ]; then
  echo "Bootstrapping Agent Native app '${APP_NAME}' from template '${TEMPLATE}'"
  npx -y "@agent-native/core@${CORE_VERSION}" create "${APP_NAME}" --standalone --template "${TEMPLATE}"
fi

cd "/workspace/${APP_NAME}"

# Work around an upstream scheduling SSR alias issue seen in calendar templates.
# Force Vite to resolve '@/components' from the app and bundle scheduling for SSR.
if [ "${TEMPLATE}" = "calendar" ] && [ -f "vite.config.ts" ]; then
  cat > vite.config.ts <<'EOF'
import { reactRouter } from "@react-router/dev/vite";
import { defineConfig } from "@agent-native/core/vite";
import { fileURLToPath, URL } from "node:url";

export default defineConfig({
  plugins: [reactRouter()],
  resolve: {
    alias: {
      "@/components": fileURLToPath(new URL("./app/components", import.meta.url)),
    },
  },
  ssr: {
    noExternal: ["@agent-native/scheduling"],
  },
  // shiki only runs in AssistantChat's useEffect — keep it out of the
  // CF Pages Functions bundle (25 MiB limit).
  ssrStubs: ["shiki"],
});
EOF
fi

pnpm install

export HOST=0.0.0.0
export PORT="${APP_PORT}"

echo "Starting Agent Native on 0.0.0.0:${APP_PORT}"
exec pnpm dev -- --host 0.0.0.0 --port "${APP_PORT}"
