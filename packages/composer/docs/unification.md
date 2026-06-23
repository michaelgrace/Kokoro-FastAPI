Added 1 todo

Your instinct to pause and unify into a monorepo before implementing the new ingestion modes (Option A) is absolutely the right move. It will reduce rework, clarify service boundaries, and make future UI (Next.js) integration cleaner.

## Why Monorepo First Is Logical
- Shared contracts: Define transcript + enrichment payload schemas once (Python pydantic models + TypeScript types generated).
- Consistent env & secrets: One .env (or layered `.env.base` + service overrides) instead of drifting configs.
- Shared utilities: Logging, HTTP client, rate limiting, hashing, OpenAI wrapper, Redis/RQ connection factory—one implementation.
- Cross-service local imports: Faster iteration than publishing internal packages prematurely.
- Simplifies future queue (RQ) adoption: Single docker-compose.yml with Redis + all workers.
- Enables coherent CI: Lint/test matrix across all services in one pipeline.
- Next.js frontend can call everything through a single API gateway (or direct internal service URLs via reverse proxy).

## Recommended Monorepo Structure (Initial Draft)

```
repo-root/
  services/
    ingest-api/            (current project moved here)
    text-rewriter-api/     (your enrichment/OpenAI service)
    ragflow/               (knowledge base/vector service)
    auth-api/              (if any future auth logic)
  frontend/
    web-app/               (Next.js; future)
  packages/
    python-shared/         (hashing, models, HTTP client wrappers)
    ts-shared/             (generated types from OpenAPI/Pydantic)
  infra/
    docker/
      docker-compose.yml
      base.Dockerfile
      ingest.Dockerfile
      rewriter.Dockerfile
      ragflow.Dockerfile
    k8s/                   (optional future)
  scripts/
    bootstrap.sh|ps1
    generate-types.py
  .env.example
  Makefile
  pyproject.toml (optional umbrella or per-service only)
```

(If you prefer leaner first pass, we can defer `packages/ts-shared` until Next.js starts.)

## Config Unification Strategy

Environment variable layering:
1. `.env.base` (shared: REDIS_URL, OPENAI_API_BASE, LOG_LEVEL)
2. `.env.ingest`, `.env.rewriter`, etc. for service-specific overrides
3. Compose loads them with `env_file` blocks

Introduce a shared settings module (python-shared):
- BaseSettings (pydantic) with common fields
- ServiceSettings extends with service-specific fields
- Single pattern for reading: `from core.settings import settings`

## Service Contracts (Core Interfaces)

Transcript (post-ingestion, pre-enrichment):
{
  id,
  video_id,
  source: srt | asr_whisper_local | asr_external,
  hash,
  text_clean,
  text_raw_available: boolean,
  language,
  duration_seconds
}

Enrichment request:
{
  transcript_id,
  text: text_clean | raw,
  style?: "default" | "concise" | ...
  target_language?: "en"
}

Enrichment response:
{
  transcript_id,
  enriched_text,
  model_version,
  processing_ms
}

## Migration & Sequencing Plan

1. Create monorepo directories (empty placeholders).
2. Move current ingestion service into `services/ingest-api`.
3. Extract shared modules (hashing, cleaner, models) into `packages/python-shared`.
4. Update import paths in ingest API to use shared package (editable install via `pip install -e packages/python-shared`).
5. Draft docker-compose.yml with:
   - ingest-api
   - text-rewriter-api (placeholder FastAPI returning stubbed enriched text for now)
   - redis
   - (optional) ragflow (can be added later)
6. Add a root Makefile with targets:
   - `bootstrap` (create venvs, install deps)
   - `up`, `down`, `logs`, `format`, `lint`, test
7. Add unified logging format (JSON lines with service name).
8. Only after this: implement ingestion modes + enrichment queue pointing to text-rewriter-api stub.
9. Later: Replace stub logic with real OpenAI/GPT call + throttling.

## Early Decisions To Lock In Now

- Python version uniform across services (e.g., 3.11 or 3.12).
- Dependency pinning style: per-service pyproject.toml with optional constraints file at root.
- Internal HTTP calls: Use httpx with retry logic (central helper).
- OpenAPI spec generation: Each service exposes `/openapi.json`. A root script aggregates or generates TypeScript types for frontend.

## Optional Nice-to-Haves (Low Lift)

- Dev reverse proxy (Traefik or nginx) mapping:
  - http://localhost/ingest
  - http://localhost/rewriter
- Root `/.tool-versions` (asdf) or `.python-version` for consensus.
- Pre-commit config for ruff/black/mypy.

## Risks If We Skip Monorepo Now

- Divergent data model names (e.g., transcript_source mismatch).
- Hard-coded URLs leaking into logic.
- Duplicate rate-limiting + retries creating inconsistencies.
- Larger refactor cost when Next.js arrives.

So yes: unifying now is the smart move.

## Next Immediate Step Options

Choose one path to proceed next:

A) Scaffold monorepo skeleton with placeholders + compose + Makefile  
B) Start by just moving current ingestion code and leave placeholders for others  
C) Pause coding: I produce a detailed step-by-step migration checklist for you to execute manually  
D) Begin implementing ingestion modes now (monorepo to follow) — not recommended given your goals

Let me know A/B/C/D (or a tweak). If you pick A or B, I’ll start creating directories and initial files right away and stub the rewriter API so future ingestion mode work can call it.