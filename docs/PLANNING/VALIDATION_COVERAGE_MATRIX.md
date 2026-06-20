# Validation Coverage Matrix

This matrix centralizes validation commands, artifact outputs, pass criteria, and owners for the current harness and MVP track.

| Gate | Command | Artifact | Pass Criteria | Owner | Current Status |
|---|---|---|---|---|---|
| Story manifest contract | docker run --rm -v ${PWD}:/workspace -w /workspace/services/api studio-harness-api:latest python tests/validate_story_manifest_contract.py | console output | STORY_MANIFEST_CONTRACT_VALID | services/api | active |
| Transcript normalization contract | docker run --rm -v ${PWD}:/workspace -w /workspace/services/api studio-harness-api:latest python tests/validate_transcript_normalization_contract.py | console output | TRANSCRIPT_NORMALIZATION_CONTRACT_VALID | services/api | active |
| Headroom compression contract | docker run --rm -v ${PWD}:/workspace -w /workspace/services/api studio-harness-api:latest python tests/validate_headroom_compression_contract.py | console output | HEADROOM_COMPRESSION_CONTRACT_VALID | services/api | active |
| Archon adapter contract | docker run --rm -v ${PWD}:/workspace -w /workspace/services/api studio-harness-api:latest python tests/validate_archon_adapter_contract.py | console output | ARCHON_ADAPTER_CONTRACT_VALID | services/api | active |
| OpenMontage adapter contract | docker run --rm -v ${PWD}:/workspace -w /workspace/services/api studio-harness-api:latest python tests/validate_openmontage_adapter_contract.py | console output | OPENMONTAGE_ADAPTER_CONTRACT_VALID | services/api | active |
| OpenMontage API error mapping | docker run --rm -v ${PWD}:/workspace -w /workspace/services/api studio-harness-api:latest python tests/validate_openmontage_api_error_mapping.py | console output | OPENMONTAGE_API_ERROR_MAPPING_VALID | services/api | active |
| Composer jobs contract | docker run --rm -v ${PWD}:/workspace -w /workspace/services/api studio-harness-api:latest python tests/validate_composer_jobs_contract.py | console output | COMPOSER_JOBS_CONTRACT_VALID | services/api | active |
| E2E harness | pwsh -File scripts/validation/run_e2e_harness.ps1 | artifacts/validation/e2e-report-<timestamp>.json | overall_pass=true | services/api | active |
| Semgrep SAST (slice) | pwsh -File scripts/validation/run_e2e_harness.ps1 -SemgrepTimeoutSeconds 120 | e2e report check security_semgrep | security_semgrep passed=true | services/api | active; one-time timeout retry enabled in harness |
| Semgrep SAST (full) | pwsh -File scripts/validation/run_e2e_harness.ps1 -SemgrepMode full -SemgrepTimeoutSeconds 600 | e2e report check security_semgrep | security_semgrep passed=true | services/api | optional path |
| Trivy vuln scan | pwsh -File scripts/validation/run_e2e_harness.ps1 | e2e report check security_trivy | security_trivy passed=true | services/api | active |
| Gitleaks secret scan | pwsh -File scripts/validation/run_e2e_harness.ps1 -EnableSecretScan; CI: .github/workflows/security-gitleaks.yml | e2e report check security_gitleaks; CI run logs | security_gitleaks passed=true locally and CI job passes | platform/security | active locally and CI passing (latest successes: https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797333505 and https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797424696) |
| Playwright API smoke | pwsh -File scripts/validation/run_e2e_harness.ps1 -EnablePlaywrightSmoke (container runner); CI: .github/workflows/ci-playwright-smoke.yml (container runner) | e2e report check playwright_shipfree_smoke; CI run logs | playwright_shipfree_smoke passed=true | shipfree | active locally, in harness, and CI passing (latest successes: https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797333495 and https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797424698) |
| Composer golden regression | pwsh -File scripts/validation/run_composer_golden_regression.ps1 | artifacts/validation/composer-golden-report-<timestamp>.json | overall_pass=true | composer migration | active |
| k6 jobs smoke | docker exec devtools-k6 k6 run /workspace/scripts/validation/k6_jobs_smoke.js --summary-export /workspace/artifacts/validation/k6-jobs-smoke-summary.json | artifacts/validation/k6-jobs-smoke-summary.json | http_req_failed rate<0.05; http_req_duration p95<800 | composer migration | in progress tuning |

## Baseline evidence snapshot

- Latest full passing harness report: artifacts/validation/e2e-report-20260618-160249.json
- Latest harness report with secret scan enabled: artifacts/validation/e2e-report-20260618-160249.json
- Latest harness report with expanded Playwright smoke scope: artifacts/validation/e2e-report-20260618-155540.json (overall_fail due to semgrep timeout; playwright_shipfree_smoke passed)
- Latest composer golden report: artifacts/validation/composer-golden-report-20260614-190231.json
- Latest gitleaks CI success (push, scoped allowlist config): https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797424696
- Prior gitleaks CI success (push): https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797333505
- Latest Playwright CI success (push): https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797424698
- Prior Playwright CI success (push): https://github.com/michaelgrace-ai/monorepo-0/actions/runs/27797333495

## Immediate follow-ups

1. Decide whether to make Playwright smoke blocking in CI now that stability has been demonstrated across multiple push runs.
2. Add semgrep full mode CI wiring (currently local/harness only).
3. Add ownership names (individuals/teams) once assignment is finalized.
