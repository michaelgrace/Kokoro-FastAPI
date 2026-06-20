# Archon-First Execution Contract (Mandatory)

This contract defines how implementation work must be executed in monorepo-0.

## Source-of-truth boundary

- This document governs repository usage policy, not Archon internals.
- Archon workflow syntax, node semantics, and runtime behavior must follow upstream Archon documentation and implementation.
- Do not redefine Archon YAML semantics in local docs.
- Do not modify `third_party/archon` internals for first-party behavior.
- Keep Archon integration through first-party adapters per `docs/CORE/20_ARCHITECTURE_BOUNDARIES.md` and `docs/THIRD_PARTY_REGISTRY.md`.

## Role boundary

- Archon is the workflow execution authority for orchestration concerns.
- Implementation agents are deterministic workers inside Archon workflows.
- If a task cannot be expressed through the current Archon workflow structure, stop and request clarification.

## Non-negotiable rules

1. All development execution must occur inside Docker containers.
2. Do not execute runtime, package, build, or test commands on host.
3. Do not create ad-hoc project structures outside established workflow directories.
4. Do not introduce new architecture patterns outside the current Archon model.
5. All changes must be deterministic, idempotent, and reversible.
6. Every orchestration-impacting implementation task must map to workflow YAML plus node-executed code.

## Ponytail acceleration profile (required)

Use ponytail-style implementation behavior to accelerate delivery:

- choose the smallest correct change that satisfies acceptance criteria
- prefer existing platform capabilities and existing dependencies before adding new code
- avoid speculative abstractions, extra layers, and unrequested scaffolding
- favor deletion and simplification when behavior is preserved

Boundary guardrails:

- do not simplify across adapter seams, contract boundaries, auth boundaries, or security checks
- preserve deterministic workflow behavior and required validation evidence
- if minimal code conflicts with boundary correctness, boundary correctness wins

Adversarial backstop:

- every milestone closure requires adversarial review plus validation evidence
- review is a backstop, not a replacement for deterministic checks and contract tests

## Required delivery pattern

1. Update or create workflow YAML.
2. Generate code executed by workflow nodes.
3. Validate deterministic behavior (same inputs -> same outputs or defined tolerance).
4. Confirm Docker-only execution path.

For non-orchestration tasks (for example isolated shell UI copy or styling), keep Docker-only and boundary rules, but workflow YAML updates are optional.

## Completion gate

A task is not complete unless all of the following are present:
- workflow YAML diff
- node code diff
- deterministic validation evidence
- Docker-only execution evidence

## Progress visibility contract (mandatory)

To prevent step churn without task closure:

1. Each work burst must target one named task and one explicit closure condition.
2. Do not add new tasks while active task closure is pending unless explicitly approved.
3. Report closure state as `Done` or `Not Done` with evidence paths.
4. Use closed outcomes as the primary progress metric, not raw todo counts.
5. If blocked, report blocker plus fallback in the same burst.

## Multi-agent git worktree model (mandatory)

To prevent context drift while increasing throughput:

1. Archon run equals one task and one git worktree.
2. Planner, implementer, validator, and reviewer may run as separate agents, but all execution state must remain attached to the same Archon run.
3. Do not mix edits from multiple active tasks inside one worktree.
4. Parallel implementation is allowed only through separate worktrees with isolated branches.
5. A worktree can merge only after deterministic validation evidence and reviewer sign-off are attached to the run.

## Exception handling

- If a request cannot be implemented within current Archon workflow structure, return:
  - why it is not currently expressible,
  - minimum workflow change required,
  - exact clarification needed.
