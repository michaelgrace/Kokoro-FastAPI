# CORE Memory Precedence

This directory is the canonical planning memory for monorepo-0.

## Override order

1. `docs/CORE/00_PRECEDENCE.md`
2. `docs/CORE/10_PRODUCT_CONSTITUTION.md`
3. `docs/CORE/20_ARCHITECTURE_BOUNDARIES.md`
4. `docs/CORE/30_MVP_TARGET.md`
5. `docs/CORE/50_SECURITY_GATES.md`
6. `docs/CORE/60_DOCKER_STACK_SAFETY.md`
7. `docs/CORE/65_ARCHON_FIRST_EXECUTION_CONTRACT.md`
8. `docs/CORE/70_DOCUMENT_LIFECYCLE.md`
9. `docs/PLANNING/*`
10. Other repository docs

When a lower-level file conflicts with a higher-level file, the higher-level file wins.

## Operating rule

- Plan first, then implement.
- Prefer PIV-sized increments.
- Favor adapters over forks for third-party systems.
- Preserve upgrade paths and remote ownership for submodules.
- Treat security gates as required completion criteria, not optional hardening.
- Local development execution is Docker-only: run install, build, test, lint, and app runtime commands in containers.
- Host shell usage is limited to git or gh operations, file editing, and Docker orchestration or inspection.
- Any destructive Docker action requires explicit user confirmation in the same turn; follow `docs/CORE/60_DOCKER_STACK_SAFETY.md`.
- Archon workflow structure is the implementation contract; follow `docs/CORE/65_ARCHON_FIRST_EXECUTION_CONTRACT.md`.
- Ponytail-style acceleration is required within boundary guardrails; minimal code never overrides seam correctness.
- Upstream Archon workflow semantics remain source-of-truth; local docs define usage policy only and must not override upstream behavior.
