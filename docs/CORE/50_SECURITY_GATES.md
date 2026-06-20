# Security Gates (Mandatory)

This file defines non-optional security validation for PIV execution.

## Policy

- Security scans are required for every MVP milestone closure.
- A milestone cannot be marked complete if required security gates are missing.
- Exceptions require explicit risk acceptance documented in `docs/PLANNING/`.

## Required gates

1. Semgrep (SAST)
- Scope: first-party code under `services/`, `packages/`, `shipfree/`, `scripts/`.
- Purpose: detect code-level security defects and risky patterns.

2. Trivy (dependencies, container, IaC)
- Scope:
  - dependency manifests in first-party code
  - API container image
  - infrastructure manifests when present
- Purpose: detect known vulnerabilities and misconfigurations.

## Release threshold

- Block release on unresolved Critical findings.
- Block release on unresolved High findings unless risk accepted and time-boxed.

## PIV integration rule

- Add Semgrep and Trivy checks to each milestone validation section.
- E2E harness report must include security gate status before final sign-off.

## Critical Contract-Truth Artifact Gate

- Contract-truth artifacts (for example `docs/PLANNING/PIV_COMP_002_CONTRACT_CATALOG.md`) require adversarial review before acceptance.
- Changes to contract status codes, error taxonomy, auth assumptions, or dependency notes must include:
  1. fixture cross-check evidence
  2. runtime evidence reference
  3. explicit change rationale in issue or PR notes
- Milestone sign-off is blocked if critical contract-truth artifact changes are merged without these checks.

## Operational safety gate (Docker)

- Any command that can stop or remove shared stack containers is a gated operation.
- Never run broad teardown commands against shared compose projects without explicit confirmation and scope review.

Blocked by default:
- `docker compose down`
- `docker compose down --remove-orphans`
- Any equivalent command that targets an entire shared project

Required safe pattern:
1. list target services first
2. stop/start only named services when possible
3. avoid project-wide teardown for routine tool migration work
4. document recovery command before executing any destructive action

Incident prevention rule:
- Utility migration work (Semgrep/Trivy/k6) must not include teardown of unrelated application stacks.