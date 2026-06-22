FROM node:22-bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
        make \
        g++ \
        python3 \
    && rm -rf /var/lib/apt/lists/*

RUN corepack enable && corepack prepare pnpm@10.17.1 --activate

WORKDIR /workspace

COPY docker/agent-native/entrypoint.sh /usr/local/bin/agent-native-entrypoint.sh
RUN chmod +x /usr/local/bin/agent-native-entrypoint.sh

ENV AGENT_NATIVE_CORE_VERSION=0.66.2
ENV AGENT_NATIVE_APP_NAME=agent-native-app
ENV AGENT_NATIVE_TEMPLATE=chat
ENV AGENT_NATIVE_PORT=3000

EXPOSE 3000

ENTRYPOINT ["/usr/local/bin/agent-native-entrypoint.sh"]
