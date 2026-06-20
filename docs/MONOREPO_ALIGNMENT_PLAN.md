# Monorepo Alignment Plan (ShipFree-Centric)

## Why this reorganization

The repository should model a single product architecture, not a bundle of unrelated apps. ShipFree is the primary shell, with first-party packages and loosely coupled third-party integrations.

## Applied in this pass

1. Rehomed legacy backend into `services/api/`.
2. Added canonical service roots:
   - `services/workers/`
   - `services/scheduler/`
   - `services/events/`
3. Updated container artifacts to use `services/api/`.
4. Updated root README to reflect target architecture and usage.

## Remaining alignment items (recommended next)

1. Convert `third_party/openmontage` to a managed external dependency strategy:
   - preferred: submodule if upstream remote should be pinned and updated independently
   - alternative: keep nested repo with documented sync process
2. Decide whether `shipfree/` should be tracked as:
   - monorepo-owned source (copied into repo), or
   - dedicated git submodule
3. Remove stale scaffold traces if no longer needed:
   - `.pi/` placeholder at root (keep if still used by local tooling)
4. Add adapter boundaries between first-party packages/services and each third-party system.

## Migration safety rules

- Do not rewrite history.
- Do not modify third-party source directly for first-party needs.
- Favor adapters over forks.
- Keep upgrades straightforward with clear ownership boundaries.
