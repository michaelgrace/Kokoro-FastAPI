# MVP005 Archon Adapter Contract

## Goal
Trigger and track pipeline runs via a first-party adapter boundary from services/api.

## Adapter
- Module: `services/api/adapters/archon_adapter.py`
- Trigger: `trigger_archon_run(story_id, project_id)`
- Lifecycle mapping: `advance_lifecycle_status(current_status, created_at_iso, simulate_elapsed_seconds=None)`

## Provider behavior
- Runtime default is strict via `ARCHON_EXECUTION_MODE=strict`.
- In strict mode, Archon engine availability is required; requests fail fast on policy violation.
- Non-strict test mode (`ARCHON_EXECUTION_MODE=test`) allows fallback behavior for isolated contract validation.
- Always returns first-party run IDs and provider run IDs.

## Lifecycle mapping
- `<2s` => `queued`
- `>=2s` => `running`
- `>=5s` => `completed`
- `failed` and `completed` remain terminal

### Mapping semantics
- Time-based transitions are deterministic and monotonic for simulation and contract validation.
- Monotonic means state only moves forward (`queued` -> `running` -> `completed`) and never regresses.
- Terminal means once a run is `failed` or `completed`, subsequent checks keep that terminal value.

### Worked examples
- `current_status=queued`, elapsed `0s` => `queued`
- `current_status=queued`, elapsed `2s` => `running`
- `current_status=running`, elapsed `5s` => `completed`
- `current_status=failed`, elapsed `100s` => `failed` (terminal)
- `current_status=completed`, elapsed `100s` => `completed` (terminal)

### Why this exists in MVP005
- Preserves a first-party API contract while enforcing Archon-first orchestration in runtime.
- Keeps fallback behavior quarantined to explicit test mode to avoid orchestration drift.

## Validation
- `python services/api/tests/validate_archon_adapter_contract.py`
- API runtime can be validated via:
  - test mode only: `GET /v1/runs/{run_id}?simulate_elapsed_seconds=0`
  - test mode only: `GET /v1/runs/{run_id}?simulate_elapsed_seconds=2`
  - test mode only: `GET /v1/runs/{run_id}?simulate_elapsed_seconds=5`

## Policy notes
- Strict runtime policy errors surface as `archon_policy_violation`.
- Silent downgrade to mock orchestration is prohibited in strict mode.
- Strict mode accepts Archon `accepted=true` queued-conversation acknowledgments even when no immediate run ID is emitted; adapter records `conversation:<platform_conversation_id>` and resolves status via Archon APIs.

## Scope boundaries
- Custom workflow authoring is out of scope for MVP-005.
