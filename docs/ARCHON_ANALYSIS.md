# Archon Upstream Analysis

This document summarizes the upstream Archon repository as it exists in `third_party/archon` at the time of inspection.

## 1. Language and dependency system

- Language: TypeScript/JavaScript, with Bun as the primary runtime and build tool.
- Dependency system: Bun workspaces (`workspaces: ["packages/*"]`) plus package-level `package.json` files.
- Core runtime dependencies include Bun, Hono, Zod, Better Auth, PostgreSQL client support, and provider SDK integrations.
- The root package uses `bun install` / `bun run ...` for development, test, lint, and build workflows.

## 2. Architecture

Archon is a TypeScript monorepo organized around a small set of packages:

- `packages/cli` — command-line entry point (`archon`)
- `packages/server` — Hono/OpenAPI backend services
- `packages/web` — dashboard UI
- `packages/workflows` — workflow execution, validation, and DAG/runtime logic
- `packages/providers` — provider registration and AI-agent integrations
- `packages/adapters` — GitHub, Slack, Telegram, Discord, and other integrations
- `packages/git`, `packages/core`, `packages/paths`, `packages/isolation` — shared runtime and platform utilities

The repository therefore behaves as a modular service stack rather than a single app.

## 3. Workflow model

Archon’s main value proposition is workflow-driven AI coding:

- Workflows are defined in YAML under `.archon/workflows/`.
- Nodes can mix deterministic operations (bash, tests, git operations) with AI prompts.
- Dependencies, loops, and human approval gates are modeled in the workflow spec.
- The workflow runtime is implemented in the `@archon/workflows` package and executes DAG-style steps over isolated worktrees.

## 4. Deployment model

- Local development is centered on Bun-based commands.
- Docker support is provided in the upstream repo via `docker-compose.yml` and `Dockerfile`.
- The default deployment can run the app with SQLite or optionally with PostgreSQL, Caddy, and auth-service profiles.
- The upstream repo also supports local data volumes and user-home persistence for AI tooling.

## 5. Public interfaces

The current public interfaces visible in the upstream code are:

- CLI interface (`archon`)
- HTTP/REST API via Hono/OpenAPI in the server package
- Web dashboard UI
- Provider integration hooks for AI assistants and community providers
- Workflow execution and automation primitives

## 6. Extension points

The upstream implementation exposes several extension mechanisms:

- Provider registry (`@archon/providers`) for AI/assistant vendors and community providers
- Platform adapters (`@archon/adapters`) for GitHub, Slack, Telegram, Discord, and other integrations
- Workflow definitions and runtime hooks for custom automation flows
- Environment/config loading from `.env` and `~/.archon/.env`
- Workspace/worktree utilities for isolated repo handling

## 7. Integration patterns

The most important integration patterns visible in the source are:

- Use `@archon/providers` to register and resolve AI providers.
- Use `@archon/adapters` for external platform entry points.
- Use `@archon/workflows` for execution of deterministic plus AI-driven flow nodes.
- Use `@archon/core`, `@archon/git`, and `@archon/paths` for shared platform utilities.
- Load configuration from project and user environment files rather than hard-coding secrets into the code.

## 8. What this means for this repo

The upstream Archon code should be treated as an external dependency, not as something to fork or modify in-place.

For this repository, the safe integration path is to:

1. keep the submodule as-is,
2. use its documented public interfaces only,
3. add adapters in this repo rather than changing upstream source,
4. and wire future services to the existing Docker network without introducing assumptions about Archon internals.
