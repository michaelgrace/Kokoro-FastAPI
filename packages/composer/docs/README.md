# Downloader Package (yt-dlp Integration)

**Package**: `@monorepo/downloader`  
**Type**: YouTube Video/Subtitle Downloader + RAGFlow Integration  
**Tech Stack**: Python, FastAPI, Flask, PostgreSQL, Docker  
**Port**: 8000 (API), 8100 (UI)

---

## Overview

The downloader package is a comprehensive YouTube content ingestion system built on top of yt-dlp. It fetches videos, subtitles (captions), metadata, and playlists from YouTube, processes them through a cleaning/enrichment pipeline, and integrates with RAGFlow for vector storage and semantic search.

### Key Features

- **Multi-format Caption Support**: VTT, SRT, JSON3 (auto-renamed from `srt-raw/` to `captions/`)
- **Dual ASR System**: Local OpenAI Whisper + External Whisper API fallback
- **RAGFlow Integration**: Automatic upload of cleaned transcripts to RAGFlow (port 9380)
- **Quality Detection**: Distinguishes manual vs auto-generated subtitles
- **Duplicate Detection**: Cross-video transcript hash matching
- **Cost Tracking**: Per-video processing cost analytics
- **Modern UI**: Dark theme, real-time job polling, download management

---

## Architecture

### Services

```
┌─────────────────────────────────────────────────────────────┐
│  Docker Compose Stack                                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │   db:5432    │  │  api:8000    │  │   ui:8100       │  │
│  │  PostgreSQL  │◄─┤   FastAPI    │◄─┤   Flask UI      │  │
│  │              │  │              │  │                 │  │
│  └──────────────┘  └──────┬───────┘  └─────────────────┘  │
│                           │                                │
│                           │ RAGFlow Upload                 │
│                           ▼                                │
│              host.docker.internal:9380                     │
│              (composer/ragflow service)                    │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Ingestion**: User submits YouTube URL → API extracts metadata
2. **Caption Fetch**: yt-dlp downloads VTT/SRT → saved to `captions/<channel>/<video>.srt`
3. **Processing**: Mechanical clean (timestamps removed, noise filtered) → `transcript_text_clean`
4. **Enrichment**: Sentence segmentation, paragraph grouping → `transcript_text_enriched`
5. **Deduplication**: Hash-based cross-video duplicate detection → `transcript_hash`
6. **Storage**: PostgreSQL metadata + RAGFlow vector upload
7. **ASR Fallback**: If no captions found, trigger Whisper transcription

---

## Quick Start

### Prerequisites

- Docker Desktop
- PowerShell (Windows) or Bash (Linux/Mac)
- PostgreSQL running (via Docker Compose)
- RAGFlow service running on port 9380 (optional but recommended)

### Initial Setup

```powershell
# 1. Navigate to package
cd packages/downloader

# 2. Copy environment template
cp .env.example .env

# 3. Configure RAGFlow (optional)
# Follow instructions in RAGFLOW_SETUP.md to get API key
# Edit .env and set:
#   RAGFLOW_ENABLED=true
#   RAGFLOW_API_URL=http://host.docker.internal:9380
#   RAGFLOW_API_KEY=your_token_here

# 4. Start services
docker compose up -d

# 5. Check health
docker compose ps
```

### Access Points

- **API**: http://localhost:8000
- **UI**: http://localhost:8100
- **API Docs**: http://localhost:8000/docs (Swagger)
- **Database**: localhost:5432 (user: postgres, db: subs)

---

## Directory Structure

```
downloader/
├── api/                    # FastAPI backend
│   ├── config.py          # Settings (captions root, RAGFlow config)
│   ├── database.py        # PostgreSQL connection
│   ├── models.py          # SQLAlchemy ORM models
│   ├── routes.py          # API endpoints
│   └── schemas.py         # Pydantic request/response schemas
├── ui/                     # Flask frontend
│   ├── app.py             # Flask application
│   ├── routes.py          # UI routes
│   ├── static/            # CSS, JS
│   └── templates/         # Jinja2 HTML templates
├── utils/                  # Utility scripts ⭐ NEW
│   ├── check_ragflow.py   # RAGFlow connectivity checker
│   └── check_vtt_clean.py # VTT download validator
├── captions/               # Caption storage ⭐ RENAMED from srt-raw/
│   └── <channel_id>/      # Organized by channel
│       └── <video_id>.srt # Raw caption files
├── data/                   # Static data files
├── docs/                   # Documentation (you are here!)
├── test/                   # yt-dlp library tests (41 files)
├── tests/                  # Custom integration tests (8 files)
├── yt_dlp/                 # yt-dlp library source
├── bin/                    # yt-dlp executables
├── bundle/                 # Build artifacts
├── devscripts/             # Development scripts
├── .env                    # Environment configuration
├── docker-compose.yml      # Service orchestration
├── Dockerfile.api          # API container
├── Dockerfile.ui           # UI container
└── pyproject.toml          # Python dependencies
```

---

## Configuration

### Environment Variables

Key settings in `.env`:

```bash
# Database
DATABASE_URL=postgresql://postgres:postgres@db:5432/subs

# RAGFlow Integration
RAGFLOW_ENABLED=true                              # Enable/disable RAGFlow uploads
RAGFLOW_API_URL=http://host.docker.internal:9380 # RAGFlow endpoint
RAGFLOW_API_KEY=ragflow_your_token_here          # API authentication

# Caption Processing
RAW_SUBS_ROOT=captions                           # Caption storage folder (was srt-raw)
ALLOWED_LANGS=en                                 # Comma-separated language codes
PREFER_AUTO_SUBS=false                           # Prefer manual over auto captions
STORE_RAW_SUBS=true                              # Save raw caption files

# Ingestion Limits
MAX_PLAYLIST_ITEMS=200                           # Max videos per playlist
INGEST_DELAY_SECONDS=1.5                         # Rate limiting delay

# ASR Fallback
LOCAL_WHISPER_API=http://localhost:9000          # External Whisper API (optional)

# UI Settings
DEFAULT_ENRICHMENT=true                          # Enable text enrichment pipeline
NOISE_TOKENS=[Music],[Applause],[Laughter]      # Tokens to filter from captions
```

---

## Usage Examples

### 1. Ingest Single Video

**Via UI**: http://localhost:8100
1. Paste YouTube URL
2. Click "Ingest"
3. Monitor job status
4. Download transcript when complete

**Via API**:
```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=VIDEO_ID"}'
```

### 2. Ingest Playlist

```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/playlist?list=PLAYLIST_ID"}'
```

### 3. Trigger ASR Fallback (No Captions Available)

```bash
curl -X POST http://localhost:8000/videos/VIDEO_ID/transcribe
```

### 4. Download Transcript

```bash
curl http://localhost:8000/videos/VIDEO_ID/transcript -o transcript.txt
```

### 5. Check Duplicates

```bash
curl http://localhost:8000/videos/duplicates?hash=TRANSCRIPT_HASH
```

---

## API Endpoints

### Ingestion
- `POST /ingest` - Submit YouTube URL for processing
- `GET /jobs` - List all jobs
- `GET /jobs/{job_id}` - Get job status
- `POST /jobs/{job_id}/cancel` - Cancel running job

### Videos
- `GET /videos` - List all videos
- `GET /videos/{video_id}` - Get video details
- `GET /videos/{video_id}/transcript` - Download transcript
- `POST /videos/{video_id}/transcribe` - Trigger ASR fallback
- `GET /videos/duplicates` - Find duplicate transcripts

### Health
- `GET /health` - Service health check
- `GET /` - API info

Full API documentation: http://localhost:8000/docs

---

## Development

### Docker-Only Policy

**Important**: All development must be done inside Docker containers. Do not install Python dependencies on the host machine.

```powershell
# Build and start
docker compose up --build

# View logs
docker compose logs -f api
docker compose logs -f ui

# Execute commands in container
docker compose exec api python -m pytest
docker compose exec api python utils/check_ragflow.py

# Restart after code changes
docker compose restart api
docker compose restart ui
```

### Testing

```powershell
# Run all tests
docker compose exec api pytest

# Run specific test file
docker compose exec api pytest tests/test_ragflow_integration.py

# Run with verbose output
docker compose exec api pytest -v

# Check coverage
docker compose exec api pytest --cov=api tests/
```

### Debugging Utilities

```powershell
# Check RAGFlow connectivity
docker compose exec api python utils/check_ragflow.py

# Validate VTT download
docker compose exec api python utils/check_vtt_clean.py
```

---

## Database Schema

### `videos` Table

```sql
CREATE TABLE videos (
    video_id VARCHAR PRIMARY KEY,
    channel_id VARCHAR,
    title TEXT,
    description TEXT,
    duration_seconds INTEGER,
    view_count BIGINT,
    upload_date DATE,
    
    -- Transcript data
    transcript_text_clean TEXT,         -- Mechanically cleaned
    transcript_text_enriched TEXT,      -- Enrichment pipeline output
    transcript_hash VARCHAR UNIQUE,     -- SHA256 for duplicate detection
    
    -- Caption metadata
    srt_path TEXT,                      -- e.g., captions/CHANNEL_ID/VIDEO_ID.srt
    srt_kind VARCHAR,                   -- manual|auto|generated|null
    srt_generated BOOLEAN DEFAULT false,-- True if ASR fallback used
    
    -- Timestamps
    last_checked_at TIMESTAMPTZ,
    first_ingested_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
```

### `jobs` Table

```sql
CREATE TABLE jobs (
    job_id UUID PRIMARY KEY,
    job_type VARCHAR,                   -- video|playlist|channel
    input_url TEXT,
    status VARCHAR,                     -- queued|running|success|error|partial
    requested_at TIMESTAMPTZ,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error_message TEXT
);
```

---

## RAGFlow Integration

### Setup

1. **Start RAGFlow** (composer package): `cd ../composer && docker compose up -d`
2. **Get API Key**: Follow `RAGFLOW_SETUP.md` instructions
3. **Configure**: Set `RAGFLOW_ENABLED=true` and `RAGFLOW_API_KEY` in `.env`
4. **Restart**: `docker compose restart api`

### How It Works

When `RAGFLOW_ENABLED=true`:
1. After transcript processing, API sends cleaned text to RAGFlow
2. Upload endpoint: `POST {RAGFLOW_API_URL}/api/v1/documents`
3. Metadata includes: video_id, channel_id, title, upload_date
4. RAGFlow indexes content for semantic search
5. Success logged; failure non-blocking (continues processing)

When `RAGFLOW_ENABLED=false`:
- Videos processed normally
- Transcripts saved to `captions/` folder
- RAGFlow upload skipped silently
- Log: `RAGFlow integration disabled`

---

## Recent Changes (October 2025)

### Cleanup & Organization
- ✅ Renamed `srt-raw/` → `captions/` (generic for all caption formats)
- ✅ Created `utils/` folder for utility scripts
- ✅ Moved `check_ragflow.py` and `check_vtt_clean.py` to `utils/`
- ✅ Archived historical chat.json (265k lines), .orig.backup files
- ✅ Updated all code references to new `captions/` path
- ✅ Clarified test folder separation (library vs custom)

See `CLEANUP-SUMMARY-20251004.md` for full details.

---

## Troubleshooting

### "No captions found for video"

- Video may not have manual or auto-generated captions
- Try ASR fallback: `POST /videos/{video_id}/transcribe`
- Check `ALLOWED_LANGS` includes video language

### RAGFlow upload fails

- Verify RAGFlow is running: `curl http://localhost:9380`
- Check API key in `.env`
- View logs: `docker compose logs api | grep -i ragflow`
- Use utility: `docker compose exec api python utils/check_ragflow.py`

### Database connection error

- Ensure PostgreSQL container is healthy: `docker compose ps`
- Check `DATABASE_URL` in `.env`
- Restart: `docker compose restart db api`

### Port conflicts

- Check if ports 8000/8100 are already in use
- Modify `docker-compose.yml` ports section
- Restart: `docker compose down && docker compose up -d`

---

## Documentation Index

- **README.md** (this file) - Package overview and quick start
- **STARTUP-CHECKLIST.md** - Step-by-step startup guide
- **RAGFLOW_SETUP.md** - RAGFlow API key configuration
- **implementation-plan.md** - Technical implementation details
- **phase1-implementation-complete.md** - Phase 1 completion summary
- **architecture-flow.md** - System architecture diagrams
- **PROJECT-CONTEXT.md** - Project background and goals
- **project-status.md** - Current development status
- **SUCCESS-SUMMARY.md** - Feature completion tracker
- **MAINTENANCE.md** - Maintenance and upgrade procedures
- **Changelog.md** - Version history (yt-dlp library)
- **Collaborators.md** - yt-dlp project contributors
- **CONTRIBUTING.md** - yt-dlp contribution guidelines
- **CLEANUP-SUMMARY-20251004.md** - Recent cleanup details

---

## License

This package embeds yt-dlp, which is licensed under the Unlicense. PyInstaller-bundled executables may include GPLv3+ licensed code. See `LICENSE` and `data/THIRD_PARTY_LICENSES.txt` for full details.

---

## Next Steps

1. **Production Readiness**
   - Migrate to persistent queue (Celery + Redis)
   - Add comprehensive health checks
   - Implement rate limiting
   - Add audit logging

2. **UI Enhancements**
   - Real-time WebSocket updates
   - Bulk operations
   - Advanced filtering/search
   - Export functionality

3. **Integration**
   - Unify with interface package (Next.js)
   - Connect to publisher pipeline
   - Integrate with transcript-processor
   - Link to speech-to-text services

4. **Data Migration**
   - Move caption files to object storage (S3/MinIO)
   - Implement auto-delete after vectorization
   - Add lifecycle management

---

**Maintainer**: Michael Grace  
**Last Updated**: October 4, 2025  
**Status**: Active Development
