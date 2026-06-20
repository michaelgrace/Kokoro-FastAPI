# H005 Gitleaks Enablement

Objective: move security_gitleaks from skipped to active in harness and CI.

## Current state

- Harness gate exists in scripts/validation/run_e2e_harness.ps1.
- Gate is opt-in via EnableSecretScan.
- Local runtime now supports fallback to devtools-gitleaks when host gitleaks is unavailable.
- Evidence: artifacts/validation/e2e-report-20260614-225023.json contains security_gitleaks passed=true.

## Option A: Local install on Windows host

1. Install via winget:
   - winget install --id Gitleaks.Gitleaks -e
2. Verify:
   - gitleaks version
3. Run harness with secret scan enabled:
   - pwsh -File scripts/validation/run_e2e_harness.ps1 -EnableSecretScan

Pros:
- Fastest path for local developer runs.

Cons:
- Requires host tool management.

## Option B: Devtools container path (recommended for consistency)

Use a dedicated gitleaks container to avoid host dependency drift.

Example one-off command:
- docker run --rm -v ${PWD}:/repo zricethezav/gitleaks:latest detect --source /repo --no-banner --redact --exit-code 1

Suggested integration:
- add gitleaks service to docker-compose.studio-devtools.yml
- update harness fallback path to docker exec devtools-gitleaks ... when local command is unavailable

Implementation status:
- implemented

Pros:
- Reproducible between local and CI.

Cons:
- Slightly more compose maintenance.

## Option C: CI-only gate first

- Keep local optional, enforce in CI pipeline.
- Command in CI job:
  - gitleaks detect --source . --no-banner --redact --exit-code 1

Implementation status:
- CI workflow scaffold added at .github/workflows/security-gitleaks.yml

Pros:
- Quick enforcement without blocking local setup.

Cons:
- Developers may only see failures post-push.

## Recommendation

1. Implement Option B as primary path.
2. Keep Option A documented as fallback.
3. Enable CI enforcement once devtools path is stable.

## Acceptance for H005 closure

- security_gitleaks executes in harness with EnableSecretScan and reports pass/fail (not skipped).
- one report artifact captured with security_gitleaks passed=true.
- CI job includes gitleaks command with fail-on-detection behavior.

Current closure state:
- first two acceptance points are complete.
- CI workflow exists; final closure requires first successful CI execution evidence.
