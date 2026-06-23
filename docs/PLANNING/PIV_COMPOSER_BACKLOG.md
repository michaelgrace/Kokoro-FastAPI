# PIV Composer Backlog (Migration Track)

## Adversarial Review Snapshot

Last updated: 2026-06-14

| Item | Status | Evidence | Last updated |
|---|---|---|---|
| PIV-COMP-001 | complete | inventory artifact and dependency map in planning docs | 2026-06-14 |
| PIV-COMP-002 | complete | runtime contract catalog plus fixtures and taxonomy | 2026-06-14 |
| PIV-COMP-003 | in progress | target architecture drafted with operational budgets and gates | 2026-06-14 |
| PIV-COMP-004 | in progress | golden corpus plan, fixtures, and regression harness with initial pass evidence | 2026-06-14 |
| PIV-COMP-005 | in progress | jobs slice implemented behind first-party service and adapter, parity and gates in progress | 2026-06-14 |
| PIV-COMP-006 | pending | shared-auth seam issue logged to reconcile composer Supabase JWT path vs BetterAuth direction and assess reusable UI extraction path into agent-native | 2026-06-22 |

## Milestone C0: Discovery and Contracts

### PIV-COMP-001 Legacy inventory and dependency graph
- Objective: enumerate legacy api-composer/app-composer scope, integrations, and dependencies.
- Validation: inventory ledger and route/domain map produced.
- Status: complete.

### PIV-COMP-002 Runtime contract capture and error taxonomy
- Objective: capture real request/response samples and error classes for prioritized routes.
- Validation: contract catalog with success/error payload fixtures.
- Dependencies: PIV-COMP-001.
- Status: complete.

### PIV-COMP-003 Composer bounded-context target architecture
- Objective: define final domain split and adapter seams.
- Validation: approved target architecture + seam map.
- Dependencies: PIV-COMP-001, PIV-COMP-002.
- Status: in progress (proposal drafted in docs/PLANNING/PIV_COMP_003_TARGET_ARCHITECTURE.md).

## Milestone C1: Baseline and First Slice

### PIV-COMP-004 Golden output corpus and regression harness
- Objective: preserve business behavior for key outputs while refactoring.
- Validation: corpus fixtures + deterministic quality checks.
- Dependencies: PIV-COMP-002.
- Status: in progress (initial corpus plan, cases, and runnable harness are committed with a passing report).

### PIV-COMP-005 First migration slice behind adapter seam
- Objective: migrate one capability into monorepo-0 first-party API with compatibility boundary.
- Validation: parity checks pass; route migrated behind adapter seam.
- Dependencies: PIV-COMP-003, PIV-COMP-004.
- Status: in progress (POST /jobs and GET /jobs/{job_id} implemented behind first-party service/adapter with parity tests and gate evidence in progress).

### PIV-COMP-006 Shared-auth legacy migration seam (Supabase -> BetterAuth)
- Objective: reconcile composer shared-auth legacy Supabase JWT path with BetterAuth target direction without breaking current composer runtime.
- Validation: auth seam decision record approved; migrated or adapterized auth contract passes compose-harness checks; extraction feasibility note completed for rendering app-composer UI inside agent-native.
- Dependencies: PIV-COMP-003, PIV-COMP-005.
- Status: pending.

## Mandatory phase gates
- contract tests updated and passing
- Semgrep gate passes
- Trivy gate passes
- k6 smoke/perf check passes for migrated routes
