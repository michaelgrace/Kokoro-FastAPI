# PIV-COMP-002 Contract Catalog (Phase 1)

## Status
- Phase 1 (static extraction): complete
- Phase 2 (runtime capture): complete (with explicit blocked-success cases captured)

## Critical Artifact Governance
- Classification: `critical_contract_truth`
- This file is a migration control artifact and not boilerplate.
- Any change to route contracts, status codes, dependency notes, or auth behavior requires adversarial review before acceptance.

Required review checks for every edit:
1. Fixture consistency check against files under `docs/PLANNING/fixtures/piv-comp-002`.
2. Runtime evidence reference for any changed status code or dependency note.
3. Explicit change log entry in issue or PR notes describing what changed and why.
4. Validation that downstream parity tests remain aligned with updated contract truth.

## Source basis
- Legacy code path: `D:/GitHub/monorepo/packages/composer/api/routes/*.py`
- Router declarations and route decorators were extracted from legacy source.

## Auth and router notes
- `content.py` router applies `Depends(get_optional_current_user)` at router level.
- Other routers currently show route-level behavior without global auth dependency declaration in extracted lines.
- Runtime confirmation:
  - `COMPOSER_AUTH_MODE=supabase` returns `401 Authentication required` for protected endpoints without bearer token.
  - `COMPOSER_AUTH_MODE=off` allows unauthenticated execution for legacy/dev runtime capture.
  - Final fixture captures were taken with `COMPOSER_AUTH_MODE=off` in isolated runtime.

## Prioritized route contracts

1. Content generate
- Method/path: `POST /api/content/generate`
- Source: `content.py:2008`
- Response model signal: `ContentGenerateResponse`
- Fixtures:
  - `content_generate_success.json`
  - `content_generate_error.json`

2. Knowledge base query
- Method/path: `POST /api/kb/query`
- Source: `content.py:2839`
- Response model signal: `KBQueryResponse`
- Fixtures:
  - `kb_query_success.json`
  - `kb_query_error.json`

3. Knowledge base chat
- Method/path: `POST /api/kb/chat`
- Source: `content.py:2957`
- Response model signal: `KBChatResponse`
- Fixtures:
  - `kb_chat_success.json`
  - `kb_chat_error.json`

4. Document upload
- Method/path: `POST /files/upload/document`
- Source: `files.py:65`
- Fixtures:
  - `upload_document_success.json`
  - `upload_document_error.json`

5. Audio upload
- Method/path: `POST /files/upload/audio`
- Source: `files.py:169`
- Fixtures:
  - `upload_audio_success.json`
  - `upload_audio_error.json`

6. Job status
- Method/path: `GET /jobs/{job_id}`
- Source: `jobs.py:12`, `jobs.py:55`
- Fixtures:
  - `job_status_success.json`
  - `job_status_error.json`

7. Video transcribe
- Method/path: `POST /videos/{video_id}/transcribe`
- Source: `videos.py:13`, `videos.py:366`
- Fixtures:
  - `video_transcribe_success.json`
  - `video_transcribe_error.json`

8. Knowledge base root
- Path prefix: `/knowledge-bases`
- Source: `knowledge_bases.py:33`
- Example methods in route set include create/list/get/update/delete and processing operations.
- Fixtures:
  - `knowledge_bases_list_success.json`
  - `knowledge_bases_list_error.json`

## Error taxonomy (initial)
- `validation_error` (HTTP 400/422): malformed inputs, missing required fields.
- `auth_error` (HTTP 401/403): unauthorized or forbidden operations.
- `not_found` (HTTP 404): missing content/kb/job/video identifiers.
- `rate_limited` (HTTP 429): quota/rate limiter rejections.
- `upstream_error` (HTTP 502/503): LLM, media, or downstream integration failure.
- `internal_error` (HTTP 500): unexpected server exceptions.

## Runtime observations (captured)
- `GET /knowledge-bases` -> `200` with empty list.
- `POST /knowledge-bases/` -> `502` when RAGFlow dataset provisioning is unavailable.
- `POST /api/content/generate` -> `400` for invalid request shape; `500` on attempted success payload in isolated runtime.
- `POST /api/kb/query` -> `404` when KB is absent.
- `POST /api/kb/chat` -> `400` when KB context is unresolved.
- `POST /files/upload/document` -> `404` when KB does not exist.
- `POST /files/upload/audio` -> `404` when KB does not exist.
- `POST /jobs/` -> `200` and queued job object.
- `GET /jobs/{job_id}` -> `200` for created job; `404` for missing job id.
- `POST /videos/{video_id}/transcribe` -> `404` when video is absent.

## Dependency notes (runtime-confirmed)
- DB dependency: startup requires PostgreSQL and successful Alembic migrations.
- Auth dependency: Supabase JWT verification is enforced unless `COMPOSER_AUTH_MODE=off`.
- Knowledge base create path depends on RAGFlow dataset provisioning.
- Content generation path depends on LLM provider configuration.
- Upload and KB query/chat paths require an existing KB record.
- Video transcribe path requires an existing video record.

## Completion criteria for #12
- Replace provisional fixtures with runtime-captured payloads for prioritized routes.
- Confirm auth requirements and status codes by execution.
- Add route-by-route dependency notes (DB tables, external calls).
