# MVP007 End-to-End Validation Harness

## Goal
Provide one-command reproducible local validation from story intake to produced artifact report.

## Command
- `pwsh -File scripts/validation/run_e2e_harness.ps1`

## Report artifact
- Output location: `artifacts/validation/e2e-report-<timestamp>.json`
- Script prints: `E2E_REPORT=<absolute-path>`

## Included checks
- Docker compose up/build
- API health
- Story manifest contract validation
- Transcript normalization contract validation
- Headroom compression contract validation
- Archon adapter contract validation
- OpenMontage adapter contract validation
- API intake + lifecycle mapping (`queued -> running -> completed`)
- API production metadata contract

## Required security gates
- Semgrep scan over first-party code before milestone closure.
- Trivy scan over API image and dependency scope before milestone closure.
- Security gate outcomes must be recorded in the report or linked issue evidence.

## Pass criteria
- All checks pass
- Structured report generated under `artifacts/validation`
- Mandatory security gates completed per `docs/CORE/50_SECURITY_GATES.md`
