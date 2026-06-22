# Docker Stack Safety (Mandatory)

This file defines non-optional safety controls for stack operations.

## Scope

Applies to both:
- active workspace stack in monorepo-0
- legacy studio stack at `D:/GitHub/monorepo/docker-compose.yml`

## Docker-only local execution (mandatory)

This repository uses Docker-only local execution for development and validation.

This rule also applies to any project or tool cloned from GitHub for evaluation, integration, or local use inside this workspace.

Mandatory decision rule:

1. Upstream README files, install guides, or host-native advisories do not override this repository's Docker-only execution policy.
2. If a cloned project cannot be run and validated through Docker, do not adopt it into the local workflow or stack.
3. Do not introduce WSL-first, VPS-first, host-package-manager, or other host-native operating paths as the default workaround for a cloned dependency.
4. Any exception must be explicitly requested by the user, documented as an exception, and kept separate from the default local operating model.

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

## Container networking rule

For container-to-container communication, prefer shared-network service DNS names over host-loopback workarounds.

Avoid by default:

1. `host.docker.internal` for container-to-container traffic
2. host-specific DNS hacks for service discovery

Use documented exceptions only when a container truly must reach a host-only service.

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

## High-risk service isolation rule

Services that can spike CPU or memory during experimentation must not join shared product stack surfaces until proven stable.

Apply this to:

1. AI agent runtimes
2. browser automation workloads
3. GPU-heavy services
4. experimental orchestration tooling

Required pattern:

1. isolate behind a separate profile or compose slice first
2. keep unrelated runtime services protected during testing
3. only merge into shared runtime surfaces after stability is validated under realistic load

Reason:

1. local resource spikes can destabilize Docker Desktop broadly
2. broad stack fallout causes rebuild cost, recovery time, and validation churn

## Production deployment rule

Production fixes ship through tracked repo changes and the normal CI or deployment pipeline, not through ad-hoc code edits on running hosts.

Blocked patterns:

1. manual source patching on VPS or host runtime containers
2. bind-mounting code as a production hotfix
3. copying untracked code into runtime containers

Allowed exception class:

1. deployment configuration or secret updates through the documented env and compose workflow

When a runtime image is missing code, the fix is to put the change in Git, build through the normal pipeline, and deploy the resulting immutable artifact.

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
