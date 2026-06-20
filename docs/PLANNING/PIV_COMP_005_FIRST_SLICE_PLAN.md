# PIV-COMP-005 First Migration Slice Plan

## Objective
Migrate one prioritized composer capability into monorepo-0 behind a first-party adapter boundary with contract parity and safe rollback.

## Selected Slice
- POST /jobs/
- GET /jobs/{job_id}

Selection basis:
- confirmed runtime success and error contracts captured in PIV-COMP-002
- selected as first slice candidate in PIV-COMP-003
- lower auth and upstream complexity than KB and generation paths

## Target Ownership
Primary bounded context owner:
- Orchestration and Run-State Context

First-party modules to introduce:
- services/api/adapters/composer_jobs_adapter.py
- services/api/composer/jobs_service.py
- services/api/composer/contracts/jobs.py

## Adapter Boundary Rules
- Route handlers must not call third-party internals directly.
- Adapter returns normalized first-party run contracts only.
- Error mapping must preserve current observable status codes.

## Migration Steps
1. Define contract models
- codify request and response schemas for job create and status get
- include 200 and 404 variants from existing fixtures

2. Introduce domain service
- route handlers delegate to jobs_service methods
- jobs_service depends only on adapter interface

3. Implement adapter
- adapter wraps legacy behavior behind stable methods
- map internal exceptions to deterministic public contract errors

4. Wire routes
- keep route paths unchanged for compatibility
- preserve current request and response shape

5. Add parity tests
- fixture-driven tests for POST /jobs/ and GET /jobs/{job_id}
- explicit checks for queued success and not_found error

6. Run gates
- semgrep gate
- trivy gate
- k6 smoke for selected routes

7. Deactivation readiness
- add feature flag to route old path through new service
- provide rollback toggle with no route-path changes

## Validation Targets
- contract parity
  - fixture comparisons against docs/PLANNING/fixtures/piv-comp-002/job_status_success.json
  - fixture comparisons against docs/PLANNING/fixtures/piv-comp-002/job_status_error.json
- security
  - no new high or critical findings in touched components
- performance
  - no regression in p95 latency for create and status routes under smoke load

## Exit Criteria
- migrated slice passes contract, parity, security, and perf gates
- route handlers use first-party service plus adapter path
- rollback switch documented and tested

## Rollback Plan
- keep previous route logic behind a feature flag branch
- switch traffic back to legacy path by config toggle
- retain fixture parity checks to confirm restored behavior
