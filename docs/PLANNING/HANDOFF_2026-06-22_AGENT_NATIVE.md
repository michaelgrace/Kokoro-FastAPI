# Handoff: Agent Native Integration (2026-06-22)

## Objective
Establish Agent Native in studio-harness as a Dockerized frontend layer that can sit behind ShipFree and in front of backend contracts, with exploration of template switching (Chat, Calendar, etc.) and multi-app workspace patterns.

## What was completed
- Added Agent Native as a submodule at third_party/agent-native.
- Pinned submodule checkout to upstream tag @agent-native/core@0.66.2 commit b4cdc93b1fa1ce37231d870abf1f41ec1d1d7a41.
- Added lightweight runtime image assets:
  - docker/agent-native/Dockerfile
  - docker/agent-native/entrypoint.sh
- Added studio-harness service entry for agent-native in docker-compose.yml.
- Added parallel side-load service `agent-native-calendar` in docker-compose.yml on host port `13111` with dedicated volume `agent_native_calendar_workspace`.
- Verified docs for:
  - auth/account behavior
  - extensibility (extensions/workspace)
  - sidecar embedding and multi-tenant model
  - template customization and template switching strategy

## Current repo state (uncommitted)
- Modified:
  - .gitmodules
  - docker-compose.yml
- Added/untracked:
  - docker/agent-native/Dockerfile
  - docker/agent-native/entrypoint.sh
- Submodule staged/modified:
  - third_party/agent-native (checked out to b4cdc93...)

## Runtime status
- Docker Desktop has been resumed.
- Validation on 2026-06-22:
  - `docker compose -f docker-compose.yml ps agent-native` shows service Up with port mapping `13110->3000`.
  - HTTP probe to `http://127.0.0.1:13110` returned `200`.
- Side-load status:
  - `agent-native-calendar` container is Up on `13111->3000`.
  - HTTP probe to `http://127.0.0.1:13111` returned `200` after bootstrap + config workaround.
  - Observed runtime error during bring-up: `Cannot find package '@/components'` from `@agent-native/scheduling` SSR path.
  - Applied workaround in `docker/agent-native/entrypoint.sh` for calendar template: rewrite `vite.config.ts` to add `resolve.alias` for `@/components` and `ssr.noExternal` for `@agent-native/scheduling`.
- Observed compose warning while running `up -d`:
  - daemon mount-path error for dependency service `api-contract` on host path `/run/desktop/mnt/host/d/GitHub-0/monorepo-0/services/api`.
  - This did not prevent `agent-native` from being Up and reachable.

## Key decisions made
- Submodule-first adoption for third-party ownership and upgrade path.
- No host-native fallback; Dockerized runtime only.
- Start with Chat template as bootstrap surface.
- Side-load additional templates via parallel service pattern first, then move to multi-app workspace when ready.

## Recommended near-term path
1. Investigate/fix the compose mount-path issue on dependency `api-contract`.
2. Keep Chat and Calendar running side-by-side for UX evaluation.
3. Decide whether to promote to true multi-app workspace deployment model.
4. If upstream releases a scheduling fix, remove local workaround from `docker/agent-native/entrypoint.sh`.
5. Commit the current integration set once runtime checks pass.

## Side-load pattern (reference)
For each additional template service:
- unique service/container name
- unique host port
- unique workspace volume
- AGENT_NATIVE_TEMPLATE set per template
- AGENT_NATIVE_APP_NAME set per app bootstrap directory

## Integration guidance for product architecture
- Treat Agent Native as UI and orchestration surface.
- Keep business data private behind first-party backend contracts.
- Persist app-specific preferences in domain tables/actions.
- Use Agent Native built-in workspace/settings for runtime customization and agent behavior.

## Open questions
- Confirm final route strategy behind ShipFree:
  - path-based proxy (recommended) vs separate subdomain.
- Confirm whether first run should remain auto-dev account behavior in local.
- Confirm when to switch from side-load mode to multi-app workspace mode.
