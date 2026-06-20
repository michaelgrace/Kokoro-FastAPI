# Monorepo Domain Contract

This contract locks top-level ownership boundaries for monorepo-0.

## Top-level domains

- `shipfree/`: customer entry portal and application shell
- `packages/`: first-party reusable capabilities
- `services/`: runtime services (api, workers, scheduler, events)
- `third_party/`: upstream external systems
- `infrastructure/`: deployment/runtime assets
- `docs/`: architecture, planning, and memory
- `scripts/`: automation utilities

## Ownership rules

1. ShipFree owns UX, auth, routing, and customer journey.
2. First-party product logic belongs in `packages/` and `services/`.
3. Third-party repos remain loosely coupled and replaceable.
4. Integration occurs through adapter seams in first-party code.
5. Story Manifest remains canonical and first-party owned.

## Change guardrails

- No top-level domain additions without architecture note in `docs/CORE`.
- No direct imports from third-party internals into ShipFree.
- No modification of third-party source for first-party behavior unless explicitly documented.
