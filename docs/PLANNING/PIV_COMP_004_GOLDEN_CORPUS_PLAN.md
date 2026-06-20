# PIV-COMP-004 Golden Output Corpus and Regression Harness

## Objective
Preserve composer business behavior during migration by creating a versioned golden corpus and deterministic regression checks.

## Scope
- fixture outputs for script, course, pdf, and rewrite formats
- deterministic quality checks
- pass or fail harness report

## Inputs
- Runtime contracts from PIV-COMP-002
- Domain boundaries from PIV-COMP-003 proposal
- Existing validation harness pattern from MVP007

## Baseline Artifact Set
- cases index: docs/PLANNING/fixtures/piv-comp-004/cases.json
- case metadata and review notes: docs/PLANNING/fixtures/piv-comp-004/README.md
- referenced source fixture payloads from docs/PLANNING/fixtures/piv-comp-002

## Deterministic Quality Checks
1. Corpus coverage checks
- required formats present: script, course, pdf, rewrite
- each case has stable id, format, source_fixture_path, and expected assertions

2. Fixture integrity checks
- each source fixture path exists
- fixture JSON is parseable
- stable file hashes are emitted into report for diff tracking

3. Contract sanity checks
- each source fixture includes route and status_code fields
- status_code value is numeric and present

## Harness Command
- pwsh -File scripts/validation/run_composer_golden_regression.ps1

## Report Artifact
- artifacts/validation/composer-golden-report-<timestamp>.json
- script prints: COMPOSER_GOLDEN_REPORT=<absolute-path>

## Pass Criteria
- all deterministic checks pass
- report generated under artifacts/validation
- baseline cases and hashes are available for versioned review

## Notes for Next Iteration
- add semantic assertions for generation quality when provider-backed success baselines are available
- add per-format transformation checks once first migration slice is integrated
