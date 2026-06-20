# PIV-COMP-003 Composer Bounded-Context Target Architecture

## Objective
Define target bounded contexts, ownership boundaries, and adapter seams for composer migration using discovery from PIV-COMP-001 and runtime contract evidence from PIV-COMP-002.

## Inputs Used
- PIV-COMP-001 inventory and dependency graph
- PIV-COMP-002 runtime contracts and error taxonomy
- Product constitution and adapter boundary policies

## Target Bounded Contexts

### 1. Composer Intake Context
Owns intake of source URLs, uploads, transcript checks, and canonical media metadata initialization.

Owns routes and capabilities:
- jobs create requests and ingestion kickoff
- file upload intake contracts
- transcript readiness checks

Owns data:
- intake request metadata
- media source identity mapping
- ingestion progress envelope

Does not own:
- long-running orchestration state machine internals
- external provider client logic

### 2. Knowledge Base Context
Owns lifecycle of KB entities and KB to media associations.

Owns routes and capabilities:
- KB create, list, read, update, delete
- KB to video association
- KB process and dedup triggers

Owns data:
- KB metadata
- KB membership links
- KB processing state snapshots

Does not own:
- RAGFlow API model details
- LLM answer generation logic

### 3. Retrieval and Chat Context
Owns retrieval query and chat contracts consumed by composer UX.

Owns routes and capabilities:
- KB query
- KB chat
- chat result normalization and citations shape

Owns data:
- query and chat request logs
- retrieval response normalization artifacts

Does not own:
- upstream vector DB internals
- LLM transport implementation

### 4. Content Composition Context
Owns generation and rewrite contracts for creator-facing outputs.

Owns routes and capabilities:
- content generate
- content rewrite and prompt refinement boundaries
- output payload schema and quality guardrails

Owns data:
- content draft metadata
- generation cost and token accounting summary

Does not own:
- provider-specific prompt execution internals

### 5. Orchestration and Run-State Context
Owns async workflow state and job progression contracts.

Owns routes and capabilities:
- job status and cancellation
- run state transitions
- retry and terminal failure mapping

Owns data:
- run status timeline
- retry counters
- normalized failure taxonomy

Does not own:
- business-domain orchestration decisions outside run contract

### 6. LLM and Preference Context
Owns model preference and generation configuration exposed to composer clients.

Owns routes and capabilities:
- llm preferences and config endpoints
- policy-safe model selection

Owns data:
- tenant or user model preference
- bounded generation configuration

Does not own:
- direct provider API request formatting

## Adapter Seams

### Seam A: Auth Boundary
- Current dependency signal: Supabase JWT checks with auth mode toggle
- Target seam: ComposerAuthGateway interface
- Rule: business handlers consume normalized user principal only

### Seam B: KB Infrastructure Boundary
- Current dependency signal: KB create blocked by RAGFlow dataset provisioning failures
- Target seam: KnowledgeInfraAdapter
- Rule: map upstream failures to explicit upstream_error contracts

### Seam C: Content Generation Boundary
- Current dependency signal: content generation success path blocked by provider config
- Target seam: GenerationProviderAdapter
- Rule: provider-specific failures normalized to deterministic internal_error or upstream_error contracts

### Seam D: Media Processing Boundary
- Current dependency signal: transcribe and upload paths depend on existing KB or media entities
- Target seam: MediaPipelineAdapter
- Rule: enforce precondition checks in first-party domain before external invocation

### Seam E: Workflow Execution Boundary
- Current dependency signal: job lifecycle present and reliable for queued and not_found responses
- Target seam: WorkflowRuntimeAdapter
- Rule: keep orchestration implementation replaceable while preserving run contract

## Ownership Boundaries
- First-party composer domains own route contracts, validation rules, and response schemas.
- Adapters own translation to third-party APIs and SDKs.
- Third-party systems own execution internals only.
- No third-party type leaks into first-party public contracts.

## Strangler Migration Map

Phase 1
- Introduce internal facades for each seam without changing external API contracts.
- Keep existing routes, route through new domain services plus adapters.

Phase 2
- Migrate read-heavy and low-risk endpoints first.
- Preserve contract parity using runtime fixtures from PIV-COMP-002.

Phase 3
- Migrate write and generation flows behind adapter seams.
- Add retry and error normalization consistency checks.

Phase 4
- Remove direct third-party coupling from route handlers.
- Keep only first-party domain services and adapters at boundary edges.

## First Migration Slice Candidate Selected
Selected candidate:
- POST /jobs/
- GET /jobs/{job_id}

Why this slice first:
- Runtime-confirmed success and error responses are already captured.
- Minimal auth complexity relative to KB and content routes.
- Clear bounded context owner: Orchestration and Run-State Context.
- High leverage for later ingestion and generation flows that depend on run lifecycle.

Slice acceptance criteria:
- Contract parity for 200 and 404 responses against existing fixtures
- No direct third-party orchestration calls from route handlers
- k6 smoke test shows no regression for status latency and error mapping

## Risks and Mitigations
1. Hidden coupling in route modules
- Mitigation: add service-layer anti-corruption mapping and contract tests before move.

2. Upstream behavior drift
- Mitigation: fixture-driven regression harness and explicit status-code mapping tests.

3. Auth-mode behavior divergence
- Mitigation: test matrix for auth on and auth off in boundary tests.

## Validation Checklist for PIV-COMP-003
- domain split proposal documented
- seam map documented
- ownership boundaries documented
- first migration slice candidate selected

## Operational Budgets and Gate Thresholds

These constraints convert architecture intent into enforceable performance, quality, and token-management policy for migrated composer slices.

### Performance SLOs (per migrated route)
- p95 latency:
	- read/status routes: <= 700 ms
	- write/generate kickoff routes: <= 1200 ms
- error rate (5xx): < 1% over validation window
- timeout budget: < 0.5% of requests

Required evidence:
1. k6 smoke output attached to milestone notes.
2. Regression comparison against previous accepted baseline for same slice.

### Token and Cost Budgets
- Every generation-capable route must emit token accounting summary fields (at minimum prompt_tokens, completion_tokens, total_tokens when available).
- Budget policy:
	- route-level soft cap: 80% of configured maximum
	- route-level hard cap: 100% of configured maximum (request rejected or degraded before overflow)
- Any cap increase requires explicit review note with expected quality gain and cost impact.

Required evidence:
1. Contract fixture proving token fields remain stable.
2. Validation note confirming soft and hard cap behavior.

### Quality Gates (golden corpus aligned)
- Deterministic contract parity: 100% for status codes and required response fields.
- Golden corpus pass rate: 100% for must-pass fixtures in current milestone.
- Error taxonomy stability: no unmapped legacy error class introduced by migration.

Required evidence:
1. `scripts/validation/run_composer_golden_regression.ps1` report artifact.
2. Contract validator pass output for affected routes.

### Concurrency, Retry, and Cache Policy
- Idempotent read/status paths may use bounded retries (max 2) with jittered backoff.
- Non-idempotent write paths must not be blindly retried without idempotency key or equivalent guard.
- Cache policy must be explicit per route class:
	- status polling routes: short TTL allowed
	- generation/chat routes: no stale cached success replay unless response provenance is preserved

Required evidence:
1. Route policy note in slice plan (retry + cache behavior).
2. Test coverage for retry boundary and no-duplicate-write guarantees.

### Milestone Blocking Rule
- PIV-COMP milestone closure is blocked if any migrated route lacks evidence for performance, token, and quality gates above.
