# Archon Submodule Extension Contract (Agent-Focused)

This document defines how we keep Archon as an upstream submodule while implementing custom SaaS requirements in first-party code.

## Purpose

- Preserve upstream compatibility and upgrade velocity.
- Prevent local fork drift in `third_party/archon`.
- Make custom behavior deterministic, testable, and auditable.
- Ensure agent work happens through approved extension seams only.

## Non-Negotiable Boundary

1. `third_party/archon` is an imported product, not a first-party feature folder.
2. First-party custom requirements belong in first-party adapters, services, workflows, and contracts.
3. Upstream Archon internals are changed only when absolutely required and only with a documented patch ledger entry.
4. Agent tasks that cross this boundary without approval must stop and request direction.

## Extension Strategy

### Preferred order

1. Configure behavior with env and config.
2. Use workflow-level composition (provider, model, node options, routing, retries).
3. Add first-party orchestration adapters around Archon APIs.
4. Add first-party domain services that call Archon as an execution backend.
5. Patch submodule internals only as a last resort.

### Approved extension seams

- First-party API services under `services/`.
- First-party UX integration under `shipfree/`.
- Workflow definitions under first-party workflow locations.
- Provider and credential policy through documented Archon config and API surfaces.
- Validation harnesses and contract tests in first-party test locations.

### Disallowed patterns

- Business logic added directly inside `third_party/archon` for convenience.
- Rewriting upstream semantics in local docs that diverge from upstream behavior.
- Hidden monkey patches without explicit ledger documentation.
- Feature work that depends on personal local subscription login state.

## SaaS Runtime Requirements

To keep pricing on demand and avoid fixed subscription lock-in:

1. Prefer usage-priced API key providers as production defaults.
2. Treat personal subscription-backed CLI auth as optional, not required.
3. Support per-tenant or per-user provider credentials where possible.
4. Track usage and cost per run for margin control and billing.
5. Enforce cost guardrails in workflow execution policy.

## Submodule Patch Governance

When a submodule patch is unavoidable:

1. Record rationale, scope, owner, and rollback plan in `docs/THIRD_PARTY_REGISTRY.md`.
2. Keep patch minimal and isolated.
3. Add tests that fail without the patch.
4. Add an upstream issue or link to upstream discussion when feasible.
5. Revalidate patch after every submodule update.

## Upgrade Discipline

For every Archon submodule bump:

1. Rebase or reapply local patch set from ledger.
2. Run first-party contract tests and workflow validation harnesses.
3. Validate provider routing, credential injection, and boot behavior.
4. Verify no boundary violations were introduced.
5. Update docs if extension seams or required env changed.

## Agent Execution Rules

All coding agents working in this repository must:

1. Read and follow:
- `docs/CORE/00_PRECEDENCE.md`
- `docs/CORE/20_ARCHITECTURE_BOUNDARIES.md`
- `docs/CORE/65_ARCHON_FIRST_EXECUTION_CONTRACT.md`
- this document

2. Classify each requested change before editing:
- config-only
- workflow composition
- first-party adapter/service
- submodule patch (explicit approval required)

3. Refuse silent boundary crossing:
- If requested behavior needs submodule internals, state it explicitly and request approval.

4. Produce evidence with each change:
- changed files
- validation steps executed
- residual risks and follow-up actions

## Required PR Checklist (Archon Integration Changes)

- [ ] No first-party business logic added to `third_party/archon` (or patch approved and logged).
- [ ] First-party extension implemented through approved seam.
- [ ] Cost model remains usage-based for production path.
- [ ] Credential flow does not depend on personal local login state.
- [ ] Validation harness and contract checks updated or re-run.
- [ ] Documentation updated (env, behavior, or boundary impact).

## Decision Rule for New Requirements

For any new requirement:

1. Can this be solved by config or workflow composition?
2. If no, can it be solved in first-party adapter/service code?
3. If no, is submodule patch truly required?
4. If yes, log patch, add tests, and define upgrade/rollback plan before merge.

This rule is mandatory for all agent-driven implementation work.
