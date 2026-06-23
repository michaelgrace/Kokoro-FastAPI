FROM node:20-alpine AS base

WORKDIR /repo

# Use pinned pnpm matching package.json.
RUN corepack enable && corepack prepare pnpm@9.15.3 --activate

FROM base AS deps

# Build context is repo root.
COPY packages/app-composer/package.json ./packages/app-composer/package.json

RUN pnpm --dir packages/app-composer install --no-frozen-lockfile

FROM base AS builder

COPY --from=deps /repo/packages/app-composer/node_modules ./packages/app-composer/node_modules
COPY packages/app-composer ./packages/app-composer

WORKDIR /repo/packages/app-composer
RUN pnpm run build

FROM node:20-alpine AS runner

WORKDIR /app
ENV NODE_ENV=production

RUN corepack enable && corepack prepare pnpm@9.15.3 --activate

COPY --from=deps /repo/packages/app-composer/node_modules ./node_modules
COPY --from=builder /repo/packages/app-composer/.next ./.next
COPY --from=builder /repo/packages/app-composer/public ./public
COPY --from=builder /repo/packages/app-composer/package.json ./package.json
COPY --from=builder /repo/packages/app-composer/next.config.ts ./next.config.ts

EXPOSE 3000

CMD ["pnpm", "start"]