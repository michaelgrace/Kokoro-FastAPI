# Monorepo Agent Rules

This file applies repo-wide unless a deeper `AGENTS.md` defines more specific local guidance.

## Precedence

Follow these canonical sources first:

1. `docs/CORE/00_PRECEDENCE.md`
2. `docs/CORE/60_DOCKER_STACK_SAFETY.md`
3. `docs/PLANNING/AGENT_EXECUTION_NOTES.md`

If upstream README guidance, tool documentation, or assumptions conflict with repo canon, repo canon wins.

## Ambiguity Rule

Do not assume intent is clear when execution model, target plane, ownership boundary, or install surface could reasonably mean more than one thing.

Ask a clarifying question before implementation when any of the following are ambiguous:

1. where a tool should run: `studio-harness`, `studio-devtools` / `dev-harness`, another container plane, or a host-only path
2. whether `install`, `run`, `set up`, or `integrate` means Dockerized service adoption, local editor tooling, backend dependency, or one-off evaluation
3. whether a dependency is meant for runtime use, control-plane use, validation-only use, or research only
4. whether a requested path would require breaking Docker-only repo policy, crossing adapter boundaries, or introducing a host-native fallback

## Clarification Contract

When ambiguity exists:

1. stop before implementation
2. name the ambiguous decision in one sentence
3. list the valid interpretations briefly
4. state which interpretation repo canon would default to, if any
5. ask for confirmation before proceeding

Example:

`"Install X" is ambiguous here: it could mean a Dockerized dev-harness service, a runtime dependency, or a local editor utility. Repo canon defaults to Dockerized adoption. Which target do you want?`

## Docker-Only Override Guard

Do not invent WSL-first, VPS-first, or host-native default paths for a cloned dependency when the repo is Docker-only.

If a cloned project cannot be run through Docker:

1. mark adoption as blocked
2. explain the Docker gap clearly
3. ask whether the user wants an explicit exception analysis

Do not silently convert that gap into a host-native implementation path.