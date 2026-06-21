FROM debian:bookworm-slim

ARG CBM_VERSION=v0.8.1
ARG CBM_ASSET=codebase-memory-mcp-ui-linux-amd64-portable.tar.gz

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl socat tar \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/codebase-memory-mcp

RUN curl -fsSL "https://github.com/DeusData/codebase-memory-mcp/releases/download/${CBM_VERSION}/${CBM_ASSET}" -o cbm.tar.gz \
 && tar -xzf cbm.tar.gz \
 && install -m 0755 codebase-memory-mcp /usr/local/bin/codebase-memory-mcp \
 && rm -f cbm.tar.gz install.sh install.ps1

WORKDIR /workspace

EXPOSE 9749

ENTRYPOINT ["codebase-memory-mcp"]
CMD ["--ui=true", "--port=9749"]