# Loop Library Adoption Plan (Archon-First)

## Purpose

Adopt Loop Library as a third-party capability source while preserving first-party orchestration boundaries.

## Decision Summary

- Default control plane: Archon through first-party adapters.
- Optional evaluation lane: Loop Library Cloudflare worker path.
- Non-goal: replacing Archon for core dev-harness or studio-harness orchestration.

## Architecture Stance

1. Loop definitions, prompts, and quality criteria can be imported or adapted from Loop Library.
2. Execution of loops in product workflows remains in first-party boundaries (services/api plus Archon adapter seams).
3. Any Cloudflare worker usage is treated as catalog and workflow research infrastructure, not default runtime.

## Dev-Harness Integration Steps

1. Define a first-party loop contract object for run trigger, verification gates, stop conditions, and escalation.
2. Add a translation step from selected Loop Library patterns to internal contract fields.
3. Run translated loops through Archon workflow execution and existing validation gates.
4. Record evidence in artifacts/validation for each adopted loop.

## Studio-Harness Usage

1. Treat studio-harness loops as bounded maintenance or validation workflows.
2. Reuse Loop Library patterns only when they map cleanly to first-party contracts and stop rules.
3. Keep all approval boundaries explicit for destructive or externally visible actions.

## Optional Docker Profile Proposal (Local Worker Development)

This is an opt-in profile for local Loop Library worker evaluation only.

### Goals

- Allow local worker testing without changing default compose services.
- Keep runtime isolated from production control-plane behavior.

### Proposed Compose Shape

- Service name: loop-library-worker
- Profile: loop-library
- Build context: third_party/loop-library/worker
- Command: npm run dev -- --host 0.0.0.0 --port 8787
- Ports: 18787:8787
- Env source: third_party/loop-library/worker/.dev.vars (local only)
- Dependencies: none required by default

### Guardrails

- Do not include profile in default compose up paths.
- Do not store production secrets in .dev.vars.
- Do not route first-party production flows through this service.
- Require explicit profile invocation for evaluation.

### Example Invocation

- docker compose --profile loop-library up -d loop-library-worker

## Exit Criteria

- Archon-first integration note approved.
- Optional Cloudflare lane documented with go/no-go criteria.
- No regression to existing first-party validation and security gates.
