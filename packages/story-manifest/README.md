# Story Manifest v0

Canonical story object contract for talking-head MVP ingestion and production.

## Ownership

- Canonical contract owned by first-party domain.
- External systems (Archon, RAGFlow, Headroom, OpenMontage) are capability providers.

## Files

- `schema/story-manifest-v0.schema.json`
- `examples/talking-head-minimal.json`

## Intake contract

ShipFree submits Story Manifest payloads to services API for orchestration.
This contract is intentionally minimal for MVP and excludes rendering details.
