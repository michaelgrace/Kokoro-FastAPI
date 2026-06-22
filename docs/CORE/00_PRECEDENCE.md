# CORE Memory Precedence

This directory is the canonical planning memory for monorepo-0.

## Override order

1. `docs/CORE/00_PRECEDENCE.md`
2. `docs/CORE/10_PRODUCT_CONSTITUTION.md`
3. `docs/CORE/15_AGENT_FIRST_OPERATING_MODEL.md`
4. `docs/CORE/20_ARCHITECTURE_BOUNDARIES.md`
5. `docs/CORE/30_MVP_TARGET.md`
6. `docs/CORE/50_SECURITY_GATES.md`
7. `docs/CORE/55_VALIDATION_DOCTRINE.md`
8. `docs/CORE/60_DOCKER_STACK_SAFETY.md`
9. `docs/CORE/65_ARCHON_FIRST_EXECUTION_CONTRACT.md`
10. `docs/CORE/70_DOCUMENT_LIFECYCLE.md`
11. `docs/PLANNING/*`
12. Other repository docs

When a lower-level file conflicts with a higher-level file, the higher-level file wins.

## Operating rule

- Plan first, then implement.
- Prefer PIV-sized increments.
- Favor adapters over forks for third-party systems.
- Preserve upgrade paths and remote ownership for submodules.
- Treat security gates as required completion criteria, not optional hardening.
- Local development execution is Docker-only: run install, build, test, lint, and app runtime commands in containers.
- Any project cloned from GitHub is Docker-only in this workspace regardless of upstream README guidance, local advisories, or host-native convenience paths.
- If a cloned project cannot be run, validated, or integrated through Docker, it is not an approved runtime dependency or workflow surface for this repo unless the user explicitly authorizes a documented exception.
- Host shell usage is limited to git or gh operations, file editing, and Docker orchestration or inspection.
- Any destructive Docker action requires explicit user confirmation in the same turn; follow `docs/CORE/60_DOCKER_STACK_SAFETY.md`.
- Archon workflow structure is the implementation contract; follow `docs/CORE/65_ARCHON_FIRST_EXECUTION_CONTRACT.md`.
- Ponytail-style acceleration is required within boundary guardrails; minimal code never overrides seam correctness.
- Upstream Archon workflow semantics remain source-of-truth; local docs define usage policy only and must not override upstream behavior.
