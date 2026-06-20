# syntax=docker.io/docker/dockerfile:1

# Use Bun's official image
FROM oven/bun:1 AS base

WORKDIR /app

# Create non-root user for security (supports Alpine and Debian-style images)
RUN (addgroup -g 1001 -S nodejs 2>/dev/null || groupadd -g 1001 nodejs) && \
    (adduser -S nextjs -u 1001 -G nodejs 2>/dev/null || useradd -m -u 1001 -g nodejs nextjs) && \
    chown -R nextjs:nodejs /app

FROM base AS deps
WORKDIR /app
COPY package.json bun.lock* ./
RUN bun install && \
    chown -R nextjs:nodejs /app

FROM base AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY --chown=nextjs:nodejs . .

ARG DATABASE_URL=postgresql://postgres:postgres@localhost:5432/shipfree
ARG BETTER_AUTH_SECRET=studio-harness-shipfree-auth-secret
ENV DATABASE_URL=${DATABASE_URL}
ENV BETTER_AUTH_SECRET=${BETTER_AUTH_SECRET}

RUN bun run build && \
    chown -R nextjs:nodejs /app

FROM base AS runner
WORKDIR /app

ENV NODE_ENV=production \
    PORT=3000 \
    HOSTNAME="0.0.0.0"

COPY --from=builder --chown=nextjs:nodejs /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next ./.next
COPY --from=builder --chown=nextjs:nodejs /app/package.json ./package.json
COPY --from=deps --chown=nextjs:nodejs /app/node_modules ./node_modules

USER nextjs

EXPOSE 3000

CMD ["bun", "run", "start", "--", "-p", "3000", "-H", "0.0.0.0"]