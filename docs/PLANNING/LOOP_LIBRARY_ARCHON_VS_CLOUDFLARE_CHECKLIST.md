# Loop Library Evaluation Checklist: Archon vs Cloudflare

## How to Use

Score each criterion as Pass, Partial, or Fail with a short evidence note.

## Recommendation Baseline

- Default: Archon-first for execution plane.
- Optional: Cloudflare worker path for catalog and loop lifecycle evaluation.

## Checklist

| Criterion | Archon Path | Cloudflare Path | Evidence Needed |
|---|---|---|---|
| First-party adapter boundary preserved | Required | Required | Mapping doc shows no direct third-party control-plane bypass |
| Deterministic run lifecycle states | Required | Required | queued/running/completed/failed mapped to first-party contract |
| Validation gate compatibility (Semgrep, Trivy, e2e, k6) | Required | Required | latest artifact links and pass summary |
| Secret management suitability | Required | Required | no production secret leakage and documented secret scopes |
| Local developer reproducibility | Strong | Medium | setup command count, failure modes, and recovery steps |
| Operational observability in harness | Strong | Medium | logs, metrics, and error classification present |
| Vendor lock-in risk | Lower | Higher | migration and fallback path documented |
| Latency and reliability for loop execution | Strong | Variable | benchmark summary and incident handling plan |
| Cost predictability | Medium | Variable | cost model with expected usage envelope |
| Policy fit with Docker-only default | Strong | Conditional | optional profile is non-default and isolated |

## Go/No-Go Rules

1. Archon remains default unless Cloudflare path matches all required criteria without boundary regressions.
2. Cloudflare lane can be marked go for evaluation only after validation and security gate compatibility is proven.
3. Production adoption of Cloudflare execution path requires explicit approval and a rollback plan.

## Decision Record Template

- Date:
- Evaluator:
- Scope:
- Archon result summary:
- Cloudflare result summary:
- Default decision:
- Optional lane decision:
- Risks accepted:
- Follow-up tasks:
