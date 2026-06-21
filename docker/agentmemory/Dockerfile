ARG III_VERSION=0.11.2

FROM iiidev/iii:${III_VERSION} AS iii-image

FROM node:22-bookworm-slim

ARG AGENTMEMORY_VERSION=0.9.27
ARG III_VERSION=0.11.2
ARG III_SDK_VERSION=0.11.2

RUN apt-get update \
 && apt-get install -y --no-install-recommends curl openssl socat tini \
 && rm -rf /var/lib/apt/lists/*

COPY --from=iii-image /app/iii /usr/local/bin/iii

WORKDIR /opt/agentmemory

RUN printf '{"name":"agentmemory-devtools","version":"1.0.0","private":true,"overrides":{"iii-sdk":"%s"}}\n' "${III_SDK_VERSION}" > package.json \
 && npm install "@agentmemory/agentmemory@${AGENTMEMORY_VERSION}" --omit=optional --no-fund --no-audit \
 && ln -s /opt/agentmemory/node_modules/.bin/agentmemory /usr/local/bin/agentmemory

COPY entrypoint.sh /usr/local/bin/agentmemory-entrypoint.sh
COPY iii-config.docker.yaml /opt/agentmemory/node_modules/@agentmemory/agentmemory/dist/iii-config.yaml

RUN chmod 0755 /usr/local/bin/agentmemory-entrypoint.sh

ENV AGENTMEMORY_III_VERSION=${III_VERSION} \
    AGENTMEMORY_III_CONFIG=/opt/agentmemory/node_modules/@agentmemory/agentmemory/dist/iii-config.yaml

EXPOSE 3911 3912 3913 3914

ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/bin/agentmemory-entrypoint.sh"]