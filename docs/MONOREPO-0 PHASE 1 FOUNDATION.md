# MONOREPO-0 PHASE 1: FOUNDATION AND ARCHON DISCOVERY

## Status

Historical bootstrap prompt. Treat as archived guidance, not an active source of truth for current execution.

Active canonical sources for agents:
- `docs/CORE/00_PRECEDENCE.md`
- `docs/CORE/10_PRODUCT_CONSTITUTION.md`
- `docs/CORE/30_MVP_TARGET.md`
- `docs/CORE/50_SECURITY_GATES.md`
- `docs/CORE/60_DOCKER_STACK_SAFETY.md`
- `docs/PLANNING/AGENT_EXECUTION_NOTES.md`

You are my setup agent.

This repository is freshly initialized.

Your goal is to establish a clean development foundation and integrate Archon as an upstream dependency without making assumptions about its internal implementation.

## DEVELOPMENT ENVIRONMENT

Host:

* Windows 11
* WSL2 Ubuntu

IDE:

* VS Code Insiders
* GitHub Copilot autonomous agent mode

Container Runtime:

* Docker Desktop with WSL2 backend

Rules:

* Backend services run in Docker containers.
* Pi Agent runs on the host inside VS Code.
* Do not create Python virtual environments.
* Do not perform local pip installs.
* Do not start backend services outside Docker.
* Do not hardcode Windows paths.

## ARCHITECTURAL PRINCIPLES

1. Preserve upstream compatibility.
2. Prefer adapters over forks.
3. Do not modify third-party source.
4. Minimize custom code.
5. Build stable interfaces.
6. Inspect before implementing.
7. Never assume undocumented APIs.

## FUTURE SERVICES

The following services currently exist in a legacy monorepo:

* PostgreSQL
* Redis
* RAGFlow
* Worker services
* APIs

These will be migrated incrementally.

Do not scaffold them.

Do not create placeholders.

Design so future services can attach to the existing Docker network without architectural changes.

## DOCKER NETWORK

An external Docker network already exists:

studio-stack-core

Use this external network.

Do not create a new network.

## TASK 1

Create the following structure:

frontend/

backend/

backend/adapters/

backend/api/

backend/services/

backend/workflows/

backend/workers/

.pi/

Use .gitkeep files where necessary.

## TASK 2

Initialize Pi Agent.

Run:

pi init

Verify successful initialization.

If initialization fails:

Stop.

Report the error.

Do not manually generate Pi files.

## TASK 3

Add Archon as a git submodule.

Clone [as: /archon](https://github.com/coleam00/Archon)

Initialize recursively.

Do not modify upstream files.

## TASK 4

Inspect Archon.

Determine:

* language
* dependency system
* architecture
* workflow model
* deployment model
* public interfaces
* extension points
* integration patterns

Generate:

docs/ARCHON_ANALYSIS.md

Do not invent APIs.

Do not generate wrapper code.

Do not scaffold integrations.

Use the current upstream implementation as the source of truth.

## TASK 5

Create a minimal FastAPI service.

GET /health

Returns:

{
"status": "ok"
}

Bind:

0.0.0.0:18011

Do not integrate Archon.

Do not create workflow endpoints.

## TASK 6

Create Docker artifacts.

Dockerfile.

docker-compose.yml.

Backend service only.

Join external network:

studio-stack-core

Expose:

18011

Mount backend source for development.

## TASK 7

Create:

.gitignore

.env.example

Include common Python, FastAPI, Docker, Node, Pi, and secret exclusions.

## TASK 8

Commit.

git add .

git commit -m "Phase 1 foundation and Archon integration"

Print commit hash.

## IMPORTANT

Archon is an upstream dependency.

Never modify Archon source.

Never invent undocumented APIs.

Do not integrate Archon until its public interfaces have been verified.


## EXECUTION RULES

Complete one numbered task at a time.

Validate completion before moving on.

If a task depends on uncertain information,
inspect upstream rather than assume.

If a task cannot be completed,
stop and explain why.

Do not continue past a failed dependency.

Do not invent APIs.

Do not perform unrequested work.