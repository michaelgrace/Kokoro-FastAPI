# MVP001 Story Manifest v0 and Ingest Contract

## Goal
Define the canonical Story Manifest v0 object and the minimal ingest handshake used by the talking-head MVP pipeline.

## Canonical schema
- Schema path: packages/story-manifest/schema/story-manifest-v0.schema.json
- Schema id: https://creatorsstudioai.com/schema/story-manifest-v0.schema.json
- Version constant: 0.1.0

## Required manifest fields
- manifest_version
- story_id
- project_id
- title
- source_media
- transcription
- pipeline

## Source media contract
- source_media is a non-empty array
- each item requires:
  - media_id
  - media_type: audio | video | youtube
  - uri

## Transcription contract
- default_format must be ragflow
- captions_required is boolean

## Pipeline contract
- orchestrator must be archon
- knowledge_backend must be ragflow
- compression_stage supports headroom_optional

## Example manifest
- Example path: packages/story-manifest/examples/talking-head-minimal.json

Example payload:

```json
{
  "manifest_version": "0.1.0",
  "story_id": "story_0001",
  "project_id": "project_shipfree_demo",
  "title": "Talking Head MVP Example",
  "source_media": [
    {
      "media_id": "media_youtube_001",
      "media_type": "youtube",
      "uri": "https://youtube.com/watch?v=example"
    }
  ],
  "transcription": {
    "default_format": "ragflow",
    "captions_required": true
  },
  "pipeline": {
    "orchestrator": "archon",
    "knowledge_backend": "ragflow",
    "compression_stage": "headroom_optional"
  }
}
```

## Ingest handshake (MVP boundary)
- Endpoint: POST /v1/intake/story
- Minimal request body:

```json
{
  "story_id": "story_0001",
  "project_id": "project_shipfree_demo",
  "manifest_version": "0.1.0"
}
```

- Minimal response body:

```json
{
  "run_id": "run_abc123def456",
  "status": "queued",
  "status_url": "/v1/runs/run_abc123def456"
}
```

## Validation
- Story manifest schema check:
  - python services/api/tests/validate_story_manifest_contract.py
- Intake and lifecycle check is covered in the E2E harness:
  - pwsh -File scripts/validation/run_e2e_harness.ps1

## Scope boundaries
- Rendering and production metadata are out of scope for MVP001.
- Advanced retrieval and generation behavior are out of scope for MVP001.
- MVP001 only defines canonical story object and ingest contract handshake.
