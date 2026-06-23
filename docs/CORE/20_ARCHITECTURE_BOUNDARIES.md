# Architecture Boundaries

## Monorepo domains

- `shipfree/`: product shell and customer portal
- `packages/`: first-party reusable capabilities
- `services/`: execution services (api/workers/scheduler/events)
- `third_party/`: external upstream systems
- `infrastructure/`: deployment/runtime assets

## Integration rules

1. No direct coupling from ShipFree to third-party internals.
2. Integrate third-party systems through first-party adapters.
3. Preserve submodule remotes and upgrade path.
4. Keep manifests/contracts in first-party domains.
5. Keep orchestration logic composable and replaceable.

## Required adapter seams

- `services/api/adapters/archon`
- `services/api/adapters/openmontage`
- `services/api/adapters/ragflow`
- `services/api/adapters/headroom`
- `packages/composer/api/services/ytdlp_service_client.py` -> `services/ytdlp-wrapper`

## yt-dlp decoupling rule

1. `third_party/yt-dlp` is the pinned upstream source-of-truth.
2. Composer and other first-party APIs must call yt-dlp through the isolated wrapper service (`services/ytdlp-wrapper`), not by embedding upstream source trees.
3. Keep first-party contract behavior stable regardless of yt-dlp wrapper implementation details.

## Archon dual-plane model

Use two distinct Archon planes to avoid coupling and drift:

1. Development control plane: Archon workflows used to plan/implement/validate repository work.
2. Product runtime plane: Archon orchestration used by the SaaS backend through `services/api/adapters/archon`.

Rules:
- Keep configuration and lifecycle separation between control-plane and product-plane containers.
- Do not let development workflow automation directly rewrite product runtime contracts.
- Product behavior changes must flow through first-party adapter contracts and validation gates.

## Docker topology and naming convention

Canonical Docker Desktop node ownership:

1. `studio-harness` owns the product runtime container `api-archon`.
2. `studio-devtools` owns development-process containers, including `archon-control` and validation tools.

Container naming convention:

1. `studio-devtools` containers use concise service names without a `devtools-` prefix.
2. `studio-harness` retains `api-archon` as the runtime backend workflow and durability engine.

Change control rule:

1. Any new service added to `docker-compose.studio-devtools.yml` must follow the no-prefix naming rule.
2. Any exception must be explicitly documented in this file before merge.

## Output contracts

All adapters must return first-party contract shapes, not upstream-native payloads.
