# PIV Backlog (Second Pass Harness)

## Scope and Status

- This file tracks the Harness plus MVP baseline track (M0 and M1).
- Composer migration work is tracked separately in `docs/PLANNING/PIV_COMPOSER_BACKLOG.md`.
- Label meaning:
	- `Second Pass Harness` indicates the post-foundation execution pass that hardens governance and validation before/alongside MVP delivery.
- Current maintenance rule:
	- Update status markers in both backlog files whenever issue state changes to keep adversarial review context current.

## Vision Guardrail (Do Not Regress)

- Product north-star: multi-user SaaS conversational video production with zero-to-near-zero edit output quality.
- First flagship lane: talking-head generation, including the "Chloe vs History" proving flow.
- Interface rule: keep API contracts stable, keep adapter contracts replaceable, keep orchestration deterministic.
- Scaling rule: optimize for path-1 (talking-head) closure, then path-2 (composer scene and unique content generation) expansion.
- Activation rule: Ragflow and Headroom are required scale capabilities for path-2 and must be integrated through first-party adapter seams.

## Path Gating (Execution Order)

### Path-1: Talking-Head First (Primary release lane)

Acceptance gates:

1. ShipFree intake interaction returns first-party run id and status URL through services API contract.
2. Archon orchestration adapter returns mapped first-party lifecycle states (queued/running/completed/failed).
3. OpenMontage production adapter returns deterministic artifact metadata for a fixed manifest fixture.
4. End-to-end validation evidence is captured as a passing harness artifact for this lane.
5. Security gates (Semgrep, Trivy, gitleaks) pass for lane-touching first-party files.

Promotion rule:

- Path-1 can be considered release-ready when all acceptance gates above are passing on current topology.

### Path-2: Composer and Knowledge Expansion (Scale lane)

Acceptance gates:

1. Ragflow runtime is active and reachable via first-party adapter seam (no direct shell coupling).
2. Transcript-to-retrieval formatting path is validated against first-party contract fixtures.
3. Headroom compression is applied as optional pre-LLM stage with token-reduction and quality guard metrics.
4. Composer content and scene generation loops run through deterministic orchestration contracts.
5. Path-2 validation artifacts are captured separately from path-1 to avoid hidden regressions.

Promotion rule:

- Path-2 can be promoted after path-1 release readiness is stable and path-2 gates pass with reproducible evidence.

## Adversarial Review Snapshot

Last updated: 2026-06-14

| Item | Status | Evidence | Last updated |
|---|---|---|---|
| PIV-HARNESS-001 | complete | docs/CORE precedence and constitutional set present | 2026-06-14 |
| PIV-HARNESS-002 | complete | README plus domain contract alignment in docs/CORE | 2026-06-14 |
| PIV-HARNESS-003 | complete | third-party registry documented in docs/THIRD_PARTY_REGISTRY.md | 2026-06-14 |
| PIV-MVP-001 | complete | story manifest schema and contract doc updated | 2026-06-14 |
| PIV-MVP-002 | in progress | API intake/lifecycle contract is validated; ShipFree intake-shell trigger is now implemented via dashboard + API proxy routes, final closure pending fresh full validation evidence | 2026-06-18 |
| PIV-MVP-003 | complete | transcript normalization contract validator passing and covered in e2e harness pass evidence | 2026-06-14 |
| PIV-MVP-004 | complete | headroom compression contract validator passing and covered in e2e harness pass evidence | 2026-06-14 |
| PIV-MVP-005 | complete | archon adapter contract/lifecycle validator passing and covered in e2e harness pass evidence | 2026-06-14 |
| PIV-MVP-006 | complete | adapter contract + fixture-backed deterministic validation + provider override policy implemented | 2026-06-14 |
| PIV-MVP-007 | complete | full harness pass captured at artifacts/validation/e2e-report-20260614-220447.json | 2026-06-14 |

Sequencing note:
- MVP-006 and MVP-007 were closed before final status reconciliation of MVP-003 through MVP-005 to prioritize deterministic adapter contracts and a reliable end-to-end validation gate.
- MVP-002 remains in progress until a fresh full validation pass is captured after the ShipFree intake-shell trigger implementation.

## Pending Workflow Additions

These items are accepted for insertion into pending workflow tracking.

### PIV-HARNESS-004: Playwright first-party E2E coverage
- Objective: add first-party Playwright suite for critical ShipFree or API-adjacent user journeys.
- Validation: Playwright smoke suite runs in CI or local harness and publishes pass or fail artifact.
- Dependencies: PIV-MVP-002, PIV-MVP-007.
- Status: in progress (workflow is active in CI and now passing on latest push commits after health-resolution and dependency-install fixes; evidence: https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797333495 and https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797424698. Remaining work is to decide when to make this gate fully blocking.)
- Task breakdown:
	1. add first-party Playwright project scaffold under `shipfree/` test path.
	2. add smoke flow for story intake trigger and run-id visibility. (implemented in shipfree/tests/e2e/api-smoke.spec.ts)
	3. add production-trigger flow assertion for talking-head request handshake. (implemented in shipfree/tests/e2e/api-smoke.spec.ts)
	4. wire Playwright command into harness or CI task with artifact output. (implemented in harness and CI at .github/workflows/ci-playwright-smoke.yml, currently non-blocking)
	5. document flake policy and retry rules.

### PIV-HARNESS-005: Secret scanning gate
- Objective: add dedicated secret scanning (for example gitleaks) to complement Semgrep and Trivy.
- Validation: scan runs in harness or CI; findings threshold and triage policy documented.
- Dependencies: PIV-HARNESS-001.
- Status: complete (harness gitleaks active via local/devtools fallback and CI workflow is active with successful runs after switching to Docker CLI invocation and adding scoped workspace allowlist config for vendored paths; evidence: https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797333505 and https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797424696).

### PIV-HARNESS-006: Runtime security probe baseline
- Objective: add lightweight runtime security probe (for example ZAP baseline or Schemathesis) after current migration slice closes.
- Validation: baseline report generated with documented false-positive policy.
- Dependencies: PIV-MVP-007.
- Status: pending (later phase).

### PIV-HARNESS-007: Validation Coverage Matrix
- Objective: document tool-to-gate mapping (contract tests, e2e, Playwright, k6, Semgrep, Trivy, secret scan, runtime probe).
- Validation: single matrix doc exists with command, artifact path, pass criteria, and owner.
- Dependencies: PIV-HARNESS-004, PIV-HARNESS-005.
- Status: in progress (starter matrix added at docs/PLANNING/VALIDATION_COVERAGE_MATRIX.md).

### PIV-HARNESS-008: Harness security-scan throughput hardening
- Objective: eliminate ambiguous long-running security-check phases in `run_e2e_harness.ps1` while preserving gate intent.
- Validation: semgrep and trivy steps emit bounded progress and deterministic completion or timeout outcome.
- Dependencies: PIV-HARNESS-005.
- Status: complete (Semgrep invocation corrected and slice scan made deterministic in harness runs).
- Current delta:
	1. per-check start or pass or fail markers are active.
	2. semgrep now has explicit process timeout control.
	3. trivy image-scan failure falls back to filesystem scan.
	4. semgrep slice scope is tightened to active first-party runtime/harness files for this milestone.
	5. semgrep invocation now runs with config `auto` without incompatible metrics flags.
	6. semgrep timeout path now performs one bounded retry with extended timeout before failing the gate.
	7. closure evidence: `artifacts/validation/e2e-report-20260614-220447.json` shows overall pass.

### PIV-HARNESS-009: Loop Library Cloudflare evaluation setup
- Objective: stand up an optional local-to-cloud evaluation path for Loop Library worker deployment assumptions (Wrangler, Durable Objects, Turnstile) without changing default studio-harness runtime.
- Validation: setup guide and profile proposal are documented; evaluation checklist captures go or no-go criteria against Archon-first orchestration boundaries.
- Dependencies: PIV-HARNESS-003.
- Status: pending.

## Milestone M0: Harness Stabilization

### PIV-HARNESS-001: Canonical memory bootstrap
- Objective: Establish `docs/CORE` precedence and constitutional memory.
- Validation: `docs/CORE` present with precedence, constitution, boundaries, MVP target.
- Dependencies: none.

### PIV-HARNESS-002: Monorepo domain contract guardrails
- Objective: Lock top-level domains and ownership rules.
- Validation: README and docs reflect domain contract; no ambiguous ownership.
- Dependencies: PIV-HARNESS-001.

### PIV-HARNESS-003: Third-party registry and lifecycle policy
- Objective: Define policy for Archon/OpenMontage/RAGFlow/Headroom upgrades.
- Validation: registry with owner/update cadence/risk surface.
- Dependencies: PIV-HARNESS-001.

## Milestone M1: Talking-Head MVP

### PIV-MVP-001: Story manifest v0 and ingest contract
- Objective: Canonical story object and ingestion contracts.
- Validation: schema + example + contract checks.
- Dependencies: PIV-HARNESS-001.

### PIV-MVP-002: ShipFree intake shell to services API
- Objective: Customer portal can create story and trigger pipeline run.
- Validation: endpoint hit and run id returned.
- Dependencies: PIV-MVP-001.

### PIV-MVP-003: Transcription-to-RAGFlow formatting path
- Objective: Transcripts normalized for RAGFlow by default.
- Validation: sample media outputs normalized chunk-ready docs.
- Dependencies: PIV-MVP-001.

### PIV-MVP-004: Headroom compression pre-LLM adapter
- Objective: Optional compression stage before LLM call.
- Validation: token reduction metrics and quality guard checks.
- Dependencies: PIV-MVP-003.

### PIV-MVP-005: Archon orchestration adapter
- Objective: ShipFree/services invoke Archon workflows through adapter boundary.
- Validation: run created, status polled, result mapped to first-party contract.
- Dependencies: PIV-MVP-002.

### PIV-MVP-006: OpenMontage production adapter
- Objective: Produce talking-head artifact through adapter path.
- Validation: deterministic artifact metadata from test manifest.
- Dependencies: PIV-MVP-005.

### PIV-MVP-007: End-to-end validation harness
- Objective: single-command local validation with report output.
- Validation: pass report generated and archived.
- Dependencies: PIV-MVP-006.
