# PIV-COMP-001 Legacy Inventory and Dependency Graph

## Objective
Enumerate legacy api-composer/app-composer scope, integrations, dependencies, and migration risk hotspots.

## Source analyzed
- Legacy repo path: D:/GitHub/monorepo
- Primary legacy components:
  - packages/composer (api-composer backend)
  - packages/app-composer (app-composer frontend)

## Inventory evidence (quantified)
- Route files under packages/composer/api/routes: 12
- Route decorators across legacy API: 79
- Service modules under packages/composer/api/services: 13
- Migration files under packages/composer/api/migrations/versions: 15
- Model modules under packages/composer/api/models: 2

## API surface inventory (legacy api-composer)
Route files under packages/composer/api/routes:
- content.py
- curator.py
- files.py
- health.py
- jobs.py
- knowledge_bases.py
- llm.py
- marketer.py
- transcript_check.py
- videos.py
- yt_playlist.py
- yt_playlists.py

## Endpoint cluster map
- Content lifecycle and prompt refinement:
  - /api/content/*
  - /api/content/generate
  - /api/kb/query
  - /api/kb/chat
- Knowledge base lifecycle:
  - /knowledge-bases/*
  - create/chat/parse/dedup/framework extraction/generate paths
- Video and transcript workflows:
  - /videos/*
  - /videos/{video_id}/transcribe
  - /transcripts/check
- Playlist and channel curation:
  - /yt-playlists/*
  - queue/re-enable/reject operations
- Job lifecycle:
  - /jobs/*
  - create/status/cancel
- File ingestion:
  - /files/upload/document
  - /files/upload/audio
- LLM configuration and preferences:
  - /llm/*

## Entrypoint and architecture signals
- FastAPI app entrypoint in packages/composer/api/main.py
- Modular router inclusion pattern for core domains (health, jobs, videos, knowledge_bases, files, transcript_check, yt_playlist, llm, content, marketer)
- SQLAlchemy-based persistence:
  - database setup in packages/composer/api/db.py
  - Alembic migrations present in packages/composer/api/migrations/versions

## Dependency and infra signals
Dependency manifests cataloged:
- packages/composer/pyproject.toml
- packages/composer/api/pyproject.toml

Runtime/integration dependency signals observed from code and route behavior:
- PostgreSQL required for core state and migration lifecycle
- Supabase auth mode support in composer auth dependency chain
- RAGFlow dependency on knowledge base create path
- LLM provider dependency on content generation paths
- Media/transcript pipeline dependencies on video ingestion/transcribe paths

## Initial risk map
1. Runtime contract drift risk
- Risk: route payloads and status codes differ from static expectations.
- Mitigation: runtime fixture capture and taxonomy in PIV-COMP-002.

2. External dependency fragility
- Risk: RAGFlow/LLM/auth provider availability affects behavior.
- Mitigation: adapter boundaries and explicit upstream error mapping.

3. Data model migration risk
- Risk: schema shape and legacy assumptions may break parity.
- Mitigation: preserve migration order awareness and build regression corpus.

4. Auth mode ambiguity risk
- Risk: different auth modes alter route access and behavior.
- Mitigation: document and test auth-on vs auth-off behavior per critical route.

5. Orchestration coupling risk
- Risk: route logic and background/job pipelines are tightly coupled.
- Mitigation: define seam map before first migration slice (PIV-COMP-003).

## Scope criteria check
- route inventory: complete
- service/dependency inventory: complete
- initial risk map: complete

## Handoff to next issue
- PIV-COMP-002 Runtime contract capture and error taxonomy consumes this inventory as the prioritization baseline.
