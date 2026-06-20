# Agent Execution Notes (Concise)

## Purpose

This file scopes responsibilities for mixed-agent execution across planning and implementation passes.

## Active Canonical Sources

Agents should prioritize these files as current authority:
- `docs/CORE/00_PRECEDENCE.md`
- `docs/CORE/10_PRODUCT_CONSTITUTION.md`
- `docs/CORE/30_MVP_TARGET.md`
- `docs/CORE/50_SECURITY_GATES.md`
- `docs/CORE/60_DOCKER_STACK_SAFETY.md`
- `docs/CORE/65_ARCHON_FIRST_EXECUTION_CONTRACT.md`

Execution contract:
- implement through Archon workflow YAML plus node code only
- keep runtime and validation Docker-only
- stop and request clarification if work cannot be expressed in current Archon workflow structure
- apply ponytail-style acceleration inside boundaries: smallest correct change, no speculative abstractions
- enforce boundary correctness over minimalism at adapters, contracts, auth, and security seams
- use adversarial review as milestone backstop, never as a substitute for deterministic validation
- treat upstream Archon docs and implementation as source-of-truth for workflow semantics; local docs are usage policy only

Historical setup prompts (for example `docs/MONOREPO-0 PHASE 1 FOUNDATION.md`) are archival context unless explicitly reactivated.

## Role split

- Planning Agent (GPT-5.3-Codex): PIV decomposition, dependency management, issue payload generation, architecture guardrails.
- Implementation Agent (small or medium coding model depending on task): execute scoped issues, produce tests, update harness docs.
- Validation Agent: verify acceptance criteria and run reports.

## Model assignment guidance

- These are routing defaults, not hardcoded model locks. They can be overridden per workflow run.
- Use explicit provider and model selectors supported by your runtime.
- Recommended defaults:
	- planning and cross-domain design: `copilot/gpt-5`
	- medium implementation and refactors: `copilot/gpt-5-mini`
	- narrow fixes and grooming: `copilot/gpt-5-nano`
- If model aliases differ in your environment, keep the role intent and map to equivalent capability tiers.
- Escalate to a larger reasoning model for cross-domain refactors or schema changes.

## Hard rules

1. Do not implement outside assigned PIV scope.
2. Do not modify third_party internals for first-party behavior.
3. Keep ShipFree as experience shell; capabilities integrate via adapters.
4. Update docs/CORE when assumptions change.
5. Every completed PIV must include validation evidence.

## Docker topology enforcement

Before closing any Docker-related task, verify and preserve:

1. `studio-harness` contains `api-archon` for product runtime workflow and durability.
2. `studio-devtools` contains `archon-control` and dev validation tools.
3. `studio-devtools` container names do not use a `devtools-` prefix.
4. `studio-harness` and `studio-devtools` may share the same Docker network; separation is by compose ownership and role, not by network isolation.
5. Run devtools lifecycle commands with explicit project naming to avoid inherited shell defaults:
	- `docker compose -p studio-devtools -f docker-compose.studio-devtools.yml up -d ...`

Required evidence for topology or naming changes:

1. `docker ps` output showing `api-archon` and `archon-control` running.
2. Health check status for `http://localhost:18011/docs` and `http://localhost:3900/api/health`.
3. Confirmation that compose ownership labels resolve to `studio-harness` and `studio-devtools` respectively.

## Operator Directive Template

Use this phrasing for long autonomous runs:

"Continue through the next N milestones in priority order. Only stop if:
1. a security-risking action would be required,
2. an ambiguity blocks safe implementation,
3. required credentials or external approvals are missing.
For each milestone, execute code + validation + evidence updates, then continue.
Report progress every completed milestone with: status, evidence file paths, and next 4-6 steps."

Execution notes:
- Increasing agent max requests helps only if a single run currently stops due request limits.
- It does not remove model/tool timeouts; use bounded checks and incremental evidence commits.

## Closure report format

Every burst should end with:
- Task: `<id or name>`
- Status: `Done` or `Not Done`
- Evidence: file paths or command outputs
- Blocker/Fallback: required only when status is `Not Done`
- Next 4-6 tasks

## Archon usage pattern

- list workflows: `archon workflow list --json`
- start run detached: `archon workflow run <workflow> "<message>" --detach`
- inspect runs: `archon workflow runs --json`
- inspect one run: `archon workflow get <run-id> --verbose --json`

## Handoff checklist

- issue id
- branch name
- acceptance criteria met/unmet
- validation command outputs
- docs touched
- risks introduced
