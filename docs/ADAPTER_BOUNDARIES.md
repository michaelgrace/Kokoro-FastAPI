# Adapter Boundaries

This document defines integration boundaries between first-party domains and third-party systems.

## Purpose

- Preserve upgrade paths for upstream dependencies.
- Keep first-party architecture controlled by product domains.
- Prevent third-party internals from dictating ShipFree design.

## Ownership Model

- ShipFree (`shipfree/`) owns creator-facing UX, auth, routing, workspaces, and story lifecycle.
- First-party reusable capabilities live in `packages/`.
- Runtime execution services live in `services/`.
- Third-party systems live in `third_party/` and are integrated via adapters.

## Third-party Boundaries

### Archon (`third_party/archon`)

- Use as workflow orchestration dependency.
- Do not import from internal/private files directly into first-party code.
- Integrate through stable command interfaces, documented APIs, or wrapper adapters in first-party code.

### OpenMontage (`third_party/openmontage`)

- Use for production/render capabilities.
- Keep local business logic in first-party domains; treat OpenMontage as capability provider.
- Avoid patching upstream internals for product-specific behavior.

## Adapter Placement

- Service adapters should live under `services/*/adapters/`.
- Package adapters should live under `packages/*/adapters/`.
- Adapters should expose stable internal interfaces to ShipFree and services.

## Rules

1. Never modify third-party source to satisfy first-party requirements unless absolutely necessary and documented.
2. Prefer composition around upstream tools over forking behavior.
3. Keep adapter interfaces small, explicit, and version-aware.
4. Document every cross-boundary dependency in module READMEs.
5. Validate integrations with health checks and contract tests where practical.
