# syntax=docker/dockerfile:1.4
FROM node:18-alpine
WORKDIR /app

# Install pinned pnpm first (rarely changes)
RUN npm install -g pnpm@9.15.3

# Copy only dependency files (better caching)
COPY package.json ./

# Install dependencies with cache mount (BuildKit feature)
RUN --mount=type=cache,target=/root/.local/share/pnpm/store \
    pnpm install --no-frozen-lockfile --prefer-offline

# Copy source code (changes frequently, so comes last)
COPY . .

EXPOSE 3000

CMD ["pnpm", "run", "dev"]