# Docker Stack Safety (Mandatory)

This file defines non-optional safety controls for stack operations.

## Scope

Applies to both:
- active workspace stack in monorepo-0
- legacy studio stack at `D:/GitHub/monorepo/docker-compose.yml`

## Docker-only local execution (mandatory)

This repository uses Docker-only local execution for development and validation.

Run in containers:
- package install
- build and compile
- tests and validation harness
- app runtime commands

Host shell allowed:
- git and gh operations
- file editing and inspection
- Docker orchestration and status checks

Blocked on host by default:
- `npm`, `pnpm`, `yarn`, `bun`
- `node`, `python`, `pytest`, `tsc`, framework dev servers

Exception process:
1. state the exact host command and why container execution is not viable
2. request explicit user approval in the same turn
3. record the exception in handoff or planning notes

## Non-destructive default

All stack operations default to non-destructive commands.

Allowed by default:
- `docker compose up -d [service ...]`
- `docker compose start [service ...]`
- `docker compose stop [service ...]`
- `docker compose ps`

Blocked by default:
- `docker compose down`
- `docker compose down --remove-orphans`
- any command that removes unrelated running services

Also blocked without explicit same-turn confirmation:
- `docker system prune`
- `docker image rm` or `docker rmi`
- `docker volume rm`

## Change protocol for container operations

1. Confirm exact compose file path.
2. Confirm exact services to affect.
3. Run non-destructive command first.
4. Validate resulting container status.
5. Record recovery command before any destructive action.

Before any action that can stop or remove containers, images, networks, or volumes:
1. explain what is broken in plain language
2. explain side effects and expected rebuild cost
3. present less destructive alternative first
4. wait for explicit user confirmation

## Shared-stack protection

`D:/GitHub/monorepo/docker-compose.yml` is a protected stack path.

Rules:
- Never run project-wide `down` on this file without explicit user approval in the same turn.
- Use profile-limited or service-limited `up` commands.
- Do not include optional/excluded services unless explicitly requested (for example: Mixpost).

## Devtools separation rule

Devtools operations (Semgrep/Trivy/k6) must not modify unrelated service containers.

Preferred:
- `docker compose -f D:/GitHub/monorepo/docker-compose.dev-graphs.yml up -d semgrep trivy k6`

## Recovery runbook

If stack disruption occurs:
1. restore utility containers:
   - `docker compose -f D:/GitHub/monorepo/docker-compose.dev-graphs.yml up -d semgrep trivy k6`
2. restore studio stack (excluding non-requested services):
   - `docker compose -f D:/GitHub/monorepo/docker-compose.yml --profile core --profile composer-app --profile ml --profile media up -d`
3. validate key containers are up via `docker ps`.

## Completion criterion

A task that touches container orchestration is not complete until:
- intended services are running
- excluded services remain excluded
- no unrelated service was taken down
