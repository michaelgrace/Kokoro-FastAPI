FROM node:22-bookworm-slim

ARG CONTAINER_USE_VERSION=v0.4.2
ARG SUPERGATEWAY_VERSION=3.4.3
ARG TARGETARCH

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl docker.io git tini \
 && rm -rf /var/lib/apt/lists/* \
 && npm install -g supergateway@${SUPERGATEWAY_VERSION}

WORKDIR /opt/container-use

RUN test -n "${TARGETARCH}" || TARGETARCH=amd64; \
    archive_name="container-use_${CONTAINER_USE_VERSION}_linux_${TARGETARCH}"; \
    curl -fsSL "https://github.com/dagger/container-use/releases/download/${CONTAINER_USE_VERSION}/${archive_name}.tar.gz" -o container-use.tar.gz; \
    tar -xzf container-use.tar.gz; \
    install -m 0755 container-use /usr/local/bin/container-use; \
    rm -f container-use.tar.gz

COPY entrypoint.sh /usr/local/bin/container-use-entrypoint.sh
RUN chmod 0755 /usr/local/bin/container-use-entrypoint.sh

WORKDIR /workspace/monorepo-0

EXPOSE 8000

ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/bin/container-use-entrypoint.sh"]