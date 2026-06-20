# Third-Party Capability Registry

This registry documents role, ownership, upgrade cadence, and integration policy for each third-party dependency.

| System | Location | Role | Adapter Owner | Upgrade Cadence | Risk Surface | Notes |
|---|---|---|---|---|---|---|
| Archon | `third_party/archon` | Orchestration/workflow execution | `services/api` | Weekly check, monthly pin update | Workflow semantics, provider integration changes | Use through orchestration adapter; avoid internal API coupling |
| OpenMontage | `third_party/openmontage` | Production/render capability | `services/api` | Bi-weekly check, monthly pin update | Rendering API and media pipeline changes | Keep output contracts first-party |
| RAGFlow | `third_party/ragflow` | Knowledge retrieval backend | `services/api` | Bi-weekly check, monthly pin update | Retrieval/chunking behavior changes | Transcriptions are normalized for RAGFlow by default |
| Headroom | `third_party/headroom` | Chunk compression before LLM handoff | `services/api` | Bi-weekly check, monthly pin update | Compression quality/token tradeoff | Optional stage before prompt assembly |

## Upgrade Process

1. Check upstream release notes and breaking changes.
2. Update submodule pointer in an isolated PR.
3. Run adapter contract validation and end-to-end smoke checks.
4. Record upgrade notes in PR and docs if contract changes are required.

## Non-goals

- Third-party internals do not define first-party domain contracts.
- No feature ownership transfer from ShipFree to third-party systems.
