# MVP-002 Intake Contract

Minimal ShipFree to services/api handshake for pipeline trigger.

## Endpoint

- `POST /v1/intake/story`

## Request body

```json
{
  "story_id": "story_0001",
  "project_id": "project_shipfree_demo",
  "manifest_version": "0.1.0"
}
```

## Response body

```json
{
  "run_id": "run_abc123def456",
  "status": "queued",
  "status_url": "/v1/runs/run_abc123def456"
}
```

## Run status endpoint

- `GET /v1/runs/{run_id}`

Example response:

```json
{
  "run_id": "run_abc123def456",
  "story_id": "story_0001",
  "project_id": "project_shipfree_demo",
  "status": "queued",
  "created_at": "2026-06-14T22:00:00+00:00"
}
```

## Validation notes

- MVP only stores run metadata in-memory.
- Scope excludes workflow execution and rendering.
- This contract is sufficient for ShipFree handshake and run-status retrieval.

## Current execution state

- API-side intake and run-status contract is implemented and validated by the e2e harness.
- ShipFree intake-shell trigger flow is implemented via dashboard trigger + ShipFree API proxy routes (`/api/intake/story` and `/api/runs/{run_id}`).
- Final closure evidence should include one full validation run that captures the ShipFree-facing trigger path in the latest report set.
