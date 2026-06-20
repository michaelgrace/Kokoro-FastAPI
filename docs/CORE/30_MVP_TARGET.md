# MVP Target (Friday)

## Goal

Working talking-head vertical slice with clear validation and minimal dependency surface.

## Required flow

1. Story intake in ShipFree.
2. Source transcription and RAGFlow-ready formatting.
3. Optional Headroom compression stage before LLM use.
4. Archon-orchestrated execution path.
5. OpenMontage-backed production step.
6. Health/trace visibility in services.

## Acceptance checkpoints

- One end-to-end run from story input to produced artifact metadata.
- Reproducible local run commands.
- Validation report captured under planning artifacts.
- No direct business logic inside third_party repos.
- Semgrep scan completed for first-party code with no unresolved Critical findings.
- Trivy scan completed for image/dependencies with no unresolved Critical findings.
