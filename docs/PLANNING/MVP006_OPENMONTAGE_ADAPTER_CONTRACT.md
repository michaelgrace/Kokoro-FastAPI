# MVP006 OpenMontage Adapter Contract

## Goal
Produce deterministic talking-head artifact metadata through a first-party OpenMontage adapter path.

## Adapter
- Module: `services/api/adapters/openmontage_adapter.py`
- Function: `produce_talking_head_metadata(manifest)`

## Determinism
- Artifact metadata is deterministic for the same manifest input.
- Deterministic fields include:
  - `artifact_id`
  - `checksum`
  - `duration_ms`

## API surface
- `POST /v1/production/talking-head`
- Request envelope:
  - `{ "manifest": { ...story manifest... } }`
  - `manifest` must satisfy story-manifest v0 required fields.
  - canonical example: `packages/story-manifest/examples/talking-head-minimal.json`
- Success response contract (`200`):
  - `artifact_id`
  - `story_id`
  - `project_id`
  - `provider`
  - `status=ready`
  - `format=mp4`
  - `duration_ms`
  - `checksum`
- Provider semantics:
  - `provider=mock_openmontage` when adapter is running in first-party deterministic mode.
  - `provider=openmontage_submodule` when OpenMontage path is present and selected.
- Deterministic contract rule:
  - for the same canonical manifest payload, `artifact_id`, `checksum`, and `duration_ms` must remain stable.

### Provider selection policy
- Current implemented selection:
  1. read `OPENMONTAGE_PROVIDER_MODE` with allowed values: `auto`, `mock`, `submodule`
  2. `auto`: select `openmontage_submodule` when submodule path exists, otherwise `mock_openmontage`
  3. `mock`: force deterministic first-party mode (`mock_openmontage`)
  4. `submodule`: require submodule presence or return `provider_unavailable`
- Submodule detection checks both `/repo/third_party/openmontage` and workspace-relative `third_party/openmontage` paths.
- Invalid `OPENMONTAGE_PROVIDER_MODE` values return `invalid_provider_mode`.
- Reliability rule:
  - first-party API contract remains stable regardless of provider selected.
- Migration intent:
  - keep deterministic mock mode as fallback for local validation and CI isolation.
  - expand submodule-backed mode without changing first-party response contract.

### Example request

```json
{
  "manifest": {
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
}
```

### Example success response

```json
{
  "artifact_id": "artifact_3d6bc0d7f7f1e4e2",
  "story_id": "story_0001",
  "project_id": "project_shipfree_demo",
  "provider": "mock_openmontage",
  "status": "ready",
  "format": "mp4",
  "duration_ms": 12840,
  "checksum": "3d6bc0d7f7f1e4e2f0e8b22b8c5ef8d9f4a2db6f0d2f1a6a12b0d6ccf3f5b901"
}
```

## Error mapping
- Missing required manifest fields -> HTTP 400 with detail code `invalid_manifest`.
- Non-validation adapter failures reserved for HTTP 502.

### Example error response (`400`)

```json
{
  "detail": {
    "code": "invalid_manifest",
    "message": "missing required field: title"
  }
}
```

## Validation
- `python services/api/tests/validate_openmontage_adapter_contract.py`
- `python services/api/tests/validate_openmontage_api_error_mapping.py`

## Next execution steps
1. Completed: add endpoint-level request and response examples to OpenAPI docs in `services/api/main.py`.
2. Completed: add negative contract tests for non-object `manifest` and empty `source_media`.
3. Completed: add fixture-backed regression sample for production metadata output under `services/api/tests/fixtures/`.
4. Completed: define provider-selection policy for real worker mode versus deterministic mock mode.
5. Completed: add e2e harness assertion for stable checksum across repeated identical manifest submissions.
6. Completed: add API-level validation for provider error mapping (`invalid_provider_mode`, `provider_unavailable`).
7. Pending: add ShipFree Playwright coverage for the production trigger path once first-party Playwright suite is introduced.
