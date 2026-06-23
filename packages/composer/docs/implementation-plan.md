# Implementation Plan: YouTube Subtitle (SRT-First) Ingestion, Text Enrichment, Deduplication, and RAG Preparation Layer

## 1. Goals (Phase 0 Summary)
Primary mission (explicit priority order):
1. Acquire subtitles (SRT preferred; auto-generated fallback) from YouTube playlists and channels (video-level ingestion is a subset)
2. Normalize and ENRICH subtitle text into grammatically coherent paragraphs suitable for knowledge base ingestion
3. Persist enriched + raw-clean transcripts in Postgres with strong dedup (by video + by content hash)
4. Support revisiting a channel/playlist months later and only fetching *new or changed* subtitle content
5. Provide a minimal API to trigger ingestion and inspect stored transcripts prior to vectorization
6. Prepare clean interfaces so a RagFlow vectorization step can be plugged in seamlessly later

Secondary (later phases):
- Video media download (optional)
- Script generation (LLM) built atop retrieval
- Multi-language expansion
- Scheduling / automation
- Migration to FastAPI for async scaling if/when needed

## 2. Functional Requirements (Updated with Enrichment Stage)
| ID | Requirement | Notes |
|----|-------------|-------|
| FR-1 | Ingest a single video by URL | Validate URL format, detect availability |
| FR-2 | Ingest playlist by URL | Paginate via yt-dlp extraction |
| FR-3 | Ingest channel (uploads/feed) | Use channel/playlist mapping |
| FR-4 | Download subtitles only (no media) | Use `skip_download` and subtitle flags |
| FR-5 | Prefer human SRT; fallback to auto | Order: manual -> auto |
| FR-6 | Normalize subtitles to plain text | Strip timestamps, merge sequential lines |
| FR-6a | Produce enriched readable prose | Sentence boundary detection, paragraph grouping |
| FR-6b | Preserve raw-clean vs enriched variants | Two text columns or companion table |
| FR-7 | Deduplicate stored transcripts | Hash on canonical cleaned text + video_id |
| FR-8 | Detect identical transcript across different video/channel | Cross-video hash index |
| FR-9 | Track ingestion jobs + status | Persist job table |
| FR-10 | Revisit playlist/channel to fetch only new | Compare known video_ids + updated_at |
| FR-11 | Queue + throttle tasks | Configurable worker concurrency (start with in-process) |
| FR-12 | Basic search (LIKE or trigram) | Pre-vector-store placeholder |
| FR-13 | Provide API to list videos + transcripts | Pagination |
| FR-14 | Provide API to regenerate cleaned/enriched transcript | Force reprocess (optionally only enrichment) |
| FR-15 | Store subtitle provenance (manual/auto) | For quality filtering |
| FR-16 | Basic auth token (optional later) | Phase 2 |
| FR-17 | Dockerized reproducible environment | Single image initially |
| FR-18 | Test coverage for core logic | Unit + minimal integration |

## 3. Non-Functional Requirements
- NFR-1: Idempotent ingestion (safe re-run)
- NFR-2: Extensible data model for future multi-language
- NFR-3: Observability hooks (structured logs JSON-ready)
- NFR-4: Reasonable performance: 100 videos ingest sequentially without crash
- NFR-5: Safe failure modes (partial playlist ingestion doesn’t block others)

## 4. Technology Choices
Area | Choice | Rationale
-----|--------|----------
API Framework | FastAPI (Phase 1) | Aligns with existing uvicorn usage and future async needs
Legacy / Optional UI Layer | Flask (proxy) or static prototype | Only if quick server-side templates required
Task Queue (Phase 1) | Internal priority queue + worker thread | Avoid overengineering early
Future Queue (Phase 2) | Celery / RQ w/ Redis | Scale out
DB | Postgres | Persistence + scalable + ready for SaaS migration
ORM | SQLAlchemy 2.x + Alembic | Migrations + type safety
HTTP Client | yt-dlp Python API | Avoid shell overhead
Subtitle Parsing | Native simple SRT parser + optional `pysubs2` | Minimal dependency surface
Sentence Segmentation | `nltk`/`spacy`/`syntok` (pluggable) | Better enrichment quality
Grammar Polishing (Optional) | LLM pass (Gemini/OpenAI) | Deferred; out of yt-dlp scope
Rate Limiting | Token bucket / sleep in worker loop | Simplicity first
Testing | pytest | Already in ecosystem
Container | python:3.12-slim + ffmpeg + yt-dlp | Lean image
Config | env vars + .env (optional) | 12-factor

## 5. Data Model (Initial)
Tables:
1. videos
```
video_id (PK, text)            # YouTube video ID
channel_id (text, index)
source_url (text)
playlist_id (text, nullable)
title (text)
published_at (timestamptz, nullable)
manual_sub_available (bool)
auto_sub_available (bool)
selected_sub_kind (enum: manual|auto|whisper_future)
transcript_hash (char(64))     # SHA256 of cleaned text
transcript_text_clean (text)   # Cleaned (mechanical) text
transcript_text_enriched (text nullable) # Enriched readable paragraphs
language (text default 'en')
last_checked_at (timestamptz)
first_ingested_at (timestamptz)
updated_at (timestamptz)

# New SRT metadata fields (added per user request):
- srt_path (text nullable)       # relative filesystem path to archived raw SRT (e.g., captions/<channel_id>/<video_id>.srt)
- srt_kind (enum: manual|auto|generated|null) # provenance of the SRT
- srt_generated (bool default false) # true if produced by ASR/transcription fallback

UNIQUE(video_id)
INDEX(channel_id, updated_at)
INDEX(transcript_hash)
```
2. jobs
```
job_id (uuid PK)
job_type (enum: video|playlist|channel)
input_url (text)
status (enum: queued|running|success|error|partial)
requested_at (timestamptz)
started_at (timestamptz)
finished_at (timestamptz)
error_message (text nullable)
items_discovered (int)
items_processed (int)
items_skipped (int)
```
3. video_sources (future multi-language or alternative transcripts)
```
id (uuid PK)
video_id (FK videos.video_id)
kind (enum: manual|auto)
language (text)
raw_format (enum: srt|vtt|other)
raw_content (text)             # Optional archival
clean_text (text)
clean_hash (char(64))
created_at
```

## 6. Ingestion & Enrichment Flow
1. API enqueues job record
2. Worker dequeues (FIFO or priority)
3. Resolve URL type (single video vs playlist vs channel)
4. Use yt-dlp to extract metadata only (`extract_flat`) to enumerate video IDs if playlist/channel
5. For each new video id not in DB:
   - Fetch subtitles (prefer manual) using yt-dlp programmatic API (`skip_download=True`, `writesubtitles=True`, `writeautomaticsub=True`, force `srt` when possible)
   - Parse SRT → raw blocks
   - If subtitles were fetched, write raw SRT to disk under `captions/<channel_id>/<video_id>.srt` and set `srt_path` and `srt_kind` in the DB
   - Mechanical clean → `transcript_text_clean`:
      * Remove timestamps
      * Merge intra-block line breaks
      * Normalize whitespace & Unicode
      * Remove noise tokens (configurable: `[Music]`, `[Applause]`)
   - Enrichment pipeline (Phase 1 basic, Phase 2 advanced):
      * Sentence segmentation (rule-based or tokenizer)
      * Group into paragraphs by pause heuristics or length
      * (Optional later) LLM grammar/polish pass; store provenance flags
      * Output to `transcript_text_enriched`
   - Hash cleaned (not enriched) text -> `transcript_hash`
   - Cross-video duplicate detection via `transcript_hash`
   - Insert row
   - If NO subtitles were found, insert/update the DB row without `srt_path` (UI will surface as "SRT not found") so user can opt-in to transcription fallback.
6. For existing video id on revisit:
   - Optionally re-check if subtitles changed (fetch hash of remote content). Start Phase 2
7. Update job counters

## 7. Dedup Strategy
- Primary dedup key: video_id (skip if exists)
- Content-level: transcript_hash
- Cross-channel duplicate detection: `SELECT video_id FROM videos WHERE transcript_hash = $1 AND video_id != $current`
- Optional future: fuzzy similarity threshold (embedding-based)

## 8. Queue & Throttling (Phase 1)
Simple implementation:
- In-memory `collections.deque`
- Worker loop pops, sets job.status=running
- Per-video sleep: configurable `INGEST_DELAY_SECONDS` (e.g., 1–2s)
- Per-playlist soft limit: configurable max items per batch
- Later: move to Redis + Celery with rate limiting primitives

## 9. API Endpoints (Phase 1 Detail)
Method | Path | Params | Description
-------|------|--------|------------
POST | /jobs/video | {url} | Enqueue single video
POST | /jobs/playlist | {url, max_items?} | Enqueue playlist ingestion
POST | /jobs/channel | {url, max_items?} | Enqueue channel ingestion
GET | /jobs/{job_id} |  | Status + counters
GET | /videos | pagination, channel_id?, duplicate=bool | List videos
GET | /videos/{video_id} |  | Full transcript metadata
GET | /videos/{video_id}/raw |  | Raw stored subtitle (future)
POST | /videos/{video_id}/reprocess |  | Force reprocess (future)
GET | /search | q=, limit= | Basic ILIKE search

## 10. Configuration (env)
Variable | Purpose | Default
---------|---------|--------
DATABASE_URL | Postgres connection | (required)
WORKER_CONCURRENCY | Future scaling | 1
INGEST_DELAY_SECONDS | Sleep between videos | 1.5
MAX_PLAYLIST_ITEMS | Safety cutoff | 200
LOG_LEVEL | logging level | INFO
ALLOWED_LANGS | Comma list | en
PREFER_AUTO_SUBS | bool flag | false

## 11. Rate / Policy Considerations
- Sleep between requests
- Avoid simultaneous multiple playlist jobs initially
- Optionally record `etag`/`last_checked_at` per playlist (Phase 2)

## 12. Testing Strategy
Layer | Tests
------|------
Subtitle parser | Unit: blocks → expected cleaned text
Dedup hash | Same text diff sources → same hash
Ingestion single video (mock yt-dlp) | Insert row
Playlist enumeration (mock) | Skips existing
API integration | Create job → poll → success
DB migrations | Alembic stamp + upgrade

## 13. Phases Summary (Revised)
Phase 1 (Now): SRT-first ingestion, mechanical cleaning, optional enrichment (default ON) (sentence & paragraph formatting), API (FastAPI), Postgres, dedup, queue, Docker, tests, filesystem archival of raw SRT.
Phase 2: Vector store (RagFlow) integration, enrichment improvements (LLM optional), revisit diff detection, multi-language groundwork, optional FastAPI migration prep.
Phase 3: LLM script generation service layer, fuzzy duplicate semantic comparison, authentication, scheduling (cron or task queue), optional grammar polishing stage.
Phase 4: SaaS hardening (multi-tenant, metrics, observability, scaling, horizontal workers, FastAPI if not already), advanced moderation/allowlists.

## 14. Migration to FastAPI (Future Option + UI Strategy)
If adopting FastAPI earlier:
- Keep Flask prototype; add a sibling `ui/` (static or minimal templated frontend) that consumes JSON
- FastAPI can coexist for API while a simple static UI (Next.js later) is developed externally
Migration enablers already planned: decoupled services, pydantic-compatible schemas, thin route handlers.

## 15. Security & Compliance Notes
- Don’t store API keys in DB unencrypted
- Provide channel allowlist (optional) to avoid accidental adult content
- Log only non-PII metadata

## 16. YouTube Data API vs yt-dlp
| Capability | yt-dlp alone | YouTube Data API Needed? | Notes |
|------------|--------------|--------------------------|-------|
List playlist videos | Yes | No | yt-dlp extracts
Channel uploads enumeration | Yes | No | via channel/playlist id
Video subtitles | Yes | No | Provided by yt-dlp
Detect removed/private early | Partial | Yes | API gives status
Quotas & official usage | No | Yes | Only if you want official compliance/reporting

You only need a Google Cloud project + API key if you choose to use official API for metadata freshness or private/unlisted handling in future.

## 17. Required Google Setup (Future, Optional)
1. Create Google Cloud Project
2. Enable YouTube Data API v3
3. Create API Key (restrict HTTP referrers or IPs) or OAuth client if private access
4. Store as `YOUTUBE_API_KEY` env var
5. Use endpoints: `playlistItems.list`, `videos.list` for updated metadata, `captions.list` only if you go official route

## 18. Open Questions / Decisions to Confirm
- Do we need playlist/channel revisit scheduling (cron) in Phase 1 or manual trigger only? (Assumed manual first)
- Keep raw subtitle files on disk for audit? (Assumed no initially; can toggle later)
- Need simple allow/deny word filtering (e.g., exclude certain channels)? (Not in Phase 1)

## 19. Initial Task Breakdown (Actionable)
✅ 1. Scaffold `app/` structure  
✅ 2. Add `pyproject.toml` (API layer) or reuse root? (Recommend separate under `api/` to avoid polluting yt-dlp core)  
✅ 3. SQLAlchemy models + Alembic env  
✅ 4. Subtitle fetch service (wrapper around yt-dlp)  
✅ 5. Cleaning + hash utils  
✅ 6. Queue + worker thread  
✅ 7. API routes (FastAPI - migrated from Flask)  
✅ 8. Tests (pytest) + mocks for yt-dlp  
✅ 9. Dockerfile + docker-compose.dev.yml (with Postgres)  
✅ 10. Basic README (run instructions)  

**Additional prioritized tasks (Phase A / Phase B):**  
✅ 11. Add `srt_path`, `srt_kind`, and `srt_generated` fields to `videos` table and create Alembic migration (Phase A)  
✅ 12. Update Pydantic `VideoRead` schema to expose `has_subtitles`, `srt_path`, `srt_kind`, `srt_generated` (Phase A)  
✅ 13. UI: two-column Recent Videos view showing "SRT found" (download link) and "SRT not found" (YouTube link) with "Generate SRT" button to enqueue fallback (Phase A)  
✅ 14. API: add `/videos/{video_id}/transcribe` endpoint to enqueue ASR fallback job (Phase A)  
✅ 15. **MODIFIED**: Implement PoC in-memory transcribe worker with **dual ASR system**: 
   - **Primary**: Local openai-whisper Python package (free, runs in container)
   - **Fallback**: External LOCAL_WHISPER_API (when configured)
   - Downloads audio via yt-dlp, produces SRT/TXT, writes to `captions/`, updates DB (Phase B PoC - **COMPLETED**)
✅ 16. **UI Enhancement**: Modern responsive dark theme implemented (`ui/static/css/modern.css`) - **COMPLETED**
✅ 17. **Job Management**: Real-time job status polling, cancel functionality, elapsed time tracking in UI - **COMPLETED**
✅ 18. **Error Handling**: Comprehensive error handling and logging for transcription pipeline - **COMPLETED**
✅ 19. **UI Download Fix**: Fixed Flask transcript download endpoint parameter handling - **COMPLETED**
✅ 20. **Full UI Testing**: Video management, job tracking, transcription system, modern dark theme all functional - **COMPLETED**

**Remaining tasks:**  
⭕ 21. **PENDING**: Test cross-channel duplicate detection with real data - Ingest multiple playlists/channels with potential duplicate content to validate duplicate detection system before vectorstore integration  
⭕ 22. Add autodelete / lifecycle task: when SRT is processed into vector store and metadata saved, schedule deletion of raw file (Phase C)  
⭕ 23. Add audit/event log entry when a channel produces duplicate transcripts across videos (alert/report) (Phase B) - **PARTIALLY COMPLETED** (logging implemented, audit table pending)  
⭕ 24. **IN PROGRESS**: Plan for migration to persistent queue (Celery + Redis) for production (Phase B)  
⭕ 25. Production readiness improvements: health checks, configuration validation, comprehensive logging

## 20. yt-dlp Subtitle Capability vs Enrichment Needs
yt-dlp Scope:
- Downloads and optionally converts subtitle formats (e.g., VTT → SRT) using CLI flags or programmatic options.
- Does NOT: perform grammatical correction, sentence reflow, or paragraph structuring beyond the original subtitle timing.
- Provides JSON metadata (title, channel, etc.) that we can leverage.

Required Custom Enrichment (our layer):
1. Mechanical cleanup (strip timestamps, merge split lines, normalize punctuation spacing)
2. Sentence boundary detection (subtitle breaks are NOT reliable sentence markers)
3. Paragraph grouping (time gap heuristic, sentence count, or length constraints)
4. Optional semantic / grammar improvement (LLM model) – deferred until later phase
5. Provenance flags: `enriched_version=basic|llm`, `grammar_pass=true|false`

Rationale: Subtitle segments are optimized for timed display, not semantic chunking; enrichment improves vector recall and lowers risk of LLM repetition.

## 22. ASR (Automatic Speech Recognition) Implementation Details

### **Dual ASR System Architecture**
The system implements a flexible dual-tier ASR approach for video transcription:

#### **Primary Method: Local OpenAI Whisper**
- **Package**: `openai-whisper>=20231117` (Python package)
- **Type**: Local, offline, free
- **Execution**: Runs inside Docker container
- **Models**: Downloads and caches whisper models automatically (default: 'base')
- **Output**: Generates both plain text and SRT with timestamps
- **Configuration**: `LOCAL_WHISPER_MODEL` env var (base/small/medium/large)

#### **Fallback Method: External Whisper API**
- **Configuration**: `LOCAL_WHISPER_API` environment variable
- **Type**: External REST API service
- **Usage**: When local whisper fails or when higher quality needed
- **Format**: Accepts audio files, returns JSON or plain text

### **Transcription Flow**
1. **Audio Download**: yt-dlp downloads best audio format to temp file
2. **Primary Attempt**: Local openai-whisper processes audio
   - Model auto-download and caching on first use
   - Generates text transcript and SRT with segment timing
   - Logs success and performance metrics
3. **Fallback Trigger**: If local whisper fails (ImportError, processing error)
   - Attempts external API call (if configured)
   - Handles various response formats (JSON/text)
4. **File Output**: Saves transcript as `.srt` (with timing) or `.txt` (plain text)
5. **Database Update**: Updates video record with transcript path and metadata

### **Configuration Options**
```bash
# Primary: Use local whisper (always available when package installed)
# No configuration needed - works out of the box

# Fallback: External API (optional, for higher quality)
LOCAL_WHISPER_API=http://host.docker.internal:8100/api/transcribe

# Model selection for local whisper
LOCAL_WHISPER_MODEL=base  # Options: tiny, base, small, medium, large
```

### **Error Handling & Resilience**
- **Graceful Degradation**: System works even if external API is unavailable
- **Import Safety**: Handles missing openai-whisper package gracefully
- **Timeout Management**: Configurable timeouts for external API calls
- **Cleanup**: Automatic cleanup of temporary audio files
- **Comprehensive Logging**: Detailed logs for debugging and monitoring

### **Dependencies Added**
- `openai-whisper>=20231117` - Local ASR capability
- Requires `ffmpeg` (already in Docker image)
- CPU-optimized (FP32 fallback from FP16 automatically)

## 23. Cross-Video Duplicate Detection System

### **Implementation Overview**
The system implements comprehensive duplicate detection to prevent content duplication in vectorstores and provide cross-channel content analysis.

#### **Core Features**
- **Hash-based Detection**: SHA256 hashing of cleaned transcript content
- **Cross-video Matching**: Identifies identical content across different videos
- **Cross-channel Analysis**: Detects content appearing on multiple channels
- **Real-time Logging**: Warns during ingestion when duplicates are found
- **API Reporting**: Comprehensive endpoints for duplicate analysis

#### **Database Schema**
- **transcript_hash**: Indexed SHA256 hash of cleaned transcript text
- **Dedup Prevention**: Video reprocessing updates existing records instead of creating duplicates

#### **API Endpoints**
```bash
# Get summary of all duplicate groups
GET /videos/duplicates/summary

# Find duplicates of specific video
GET /videos/{video_id}/duplicates

# Find content appearing across multiple channels
GET /videos/duplicates/cross-channel
```

#### **Automatic Duplicate Handling**
1. **Same Video Reprocessing**: Updates existing record, preserves single source
2. **Cross-video Detection**: Logs warnings with channel information
3. **Hash Comparison**: Exact matching prevents near-duplicate false positives

#### **Logging Output Example**
```
WARNING [api.services.ingest] Duplicate transcript detected for video ABC123 (hash=d4e5f6a7b8c9). 
Found 2 duplicates across 2 channels: ['UCChannelA', 'UCChannelB']
```

#### **Vectorstore Protection Strategy**
- **Prevents Duplication**: Ensures clean, deduplicated content for vector ingestion
- **Audit Trail**: Complete tracking of duplicate sources
- **Channel Priority**: Enables choosing preferred source for vectorization

#### **Testing Requirements**
- **Cross-channel Validation**: Ingest multiple channels with suspected duplicate content
- **Duplicate Reporting**: Verify API endpoints provide accurate duplicate analysis
- **Vectorstore Integration**: Ensure duplicate prevention works before vector ingestion

## 24. Documentation Maintenance Instructions

### **Status Update Protocol**
When updating implementation status, follow these guidelines:

#### **Completion Marking**
- ✅ **Mark as COMPLETED**: Add checkmark and "COMPLETED" status
- ⭕ **Keep as pending**: Use circle for not-started tasks
- 🔄 **Mark as IN PROGRESS**: For actively worked items

#### **Obsolescence Handling**
- **Never delete completed items** - maintain historical record
- **Mark as OBSOLETE**: If requirements changed, mark as "OBSOLETE - [reason]"
- **Preserve context**: Keep original task description with status updates

#### **Status Examples**
```
✅ 15. Task Name - **COMPLETED**
⭕ 16. Task Name - **PENDING**  
🔄 17. Task Name - **IN PROGRESS**
❌ 18. Task Name - **OBSOLETE** - Requirements changed to use different approach
```

#### **Update Requirements**
- **Maintain chronological order** of task numbering
- **Add completion details** when marking tasks complete
- **Document decisions** for obsolete items
- **Update cross-references** in related sections

### **Section Updates Required**
When marking tasks complete, also update:
1. **Technology Choices** section (if tech decisions changed)
2. **API Endpoints** section (for new endpoints)
3. **Configuration** section (for new env vars)
4. **Dependencies** section (for new packages)

## 25. Glossary
Term | Meaning
-----|--------
SRT | SubRip subtitle format
Auto Sub | YouTube auto-generated caption
Manual Sub | Creator-uploaded caption
Transcript Hash | SHA256 of normalized cleaned (pre-enrichment) text
Enriched Transcript | Human-friendly paragraphized version of cleaned text
Mechanical Clean | Deterministic normalization before enrichment

---
End of implementation plan (updated with SRT-first + enrichment focus).
