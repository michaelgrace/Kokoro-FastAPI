# Composer/Downloader Project - Reorientation (Nov 8, 2025)

**Date**: November 8, 2025  
**Purpose**: Reconnect with project after 1-month hiatus  
**Goal**: Complete workflow pipeline and finalize UI in 1-2 days

---

## 🎯 Project Vision

**Mission**: Build AI-powered knowledge bases from YouTube channels (quantum consciousness focus) to generate unique, RAG-enhanced content.

**Workflow**: YouTube → Transcripts → Clean Text → RAGFlow Vector DB → AI Content Generation

---

## 📦 Current Package Ecosystem

### 1. **downloader** (Main Pipeline)
**Status**: ✅ 98% Complete  
**Tech**: Python, FastAPI, Flask, PostgreSQL, yt-dlp  
**Ports**: 8000 (API), 8100 (UI)

**What it does**:
- Downloads YouTube videos/channels/playlists
- Extracts transcripts (VTT/SRT/JSON3)
- Stores metadata in PostgreSQL
- Sends to RAGFlow for vectorization

**Current State**:
- ✅ YouTube download working
- ✅ Transcript extraction working
- ✅ RAGFlow integration configured
- ✅ PostgreSQL storage working
- ✅ Flask UI prototype complete
- ⏳ **Need**: NextJS UI migration

### 2. **composer** (RAGFlow Knowledge Base)
**Status**: ✅ Running  
**Tech**: RAGFlow (vector database)  
**Port**: 9380 (API), 8080 (UI)

**What it does**:
- Receives cleaned transcripts from downloader
- Vectorizes text for semantic search
- Provides RAG endpoints for content generation
- Builds topic-specific knowledge bases

**Current State**:
- ✅ RAGFlow deployed in Docker
- ✅ API key configured
- ✅ Integration tested with downloader
- ✅ Knowledge base creation working

### 3. **docling-wrapper** (Text Cleaning Pipeline)
**Status**: ✅ 95% Complete  
**Tech**: FastAPI, Docling, OpenAI  
**Port**: 1421 (API)

**What it does**:
- Converts VTT transcripts to clean text
- Restores punctuation and capitalization
- Uses OpenAI GPT-3.5-turbo for best quality
- Prepares text for RAGFlow ingestion

**Current State**:
- ✅ 4 punctuation strategies implemented
- ✅ OpenAI integration working (RECOMMENDED)
- ✅ Standalone API working
- ⏳ **Need**: Direct integration with downloader

### 4. **docling-ui** (Text Cleaning UI - PROTOTYPE)
**Status**: ⚠️ To be deprecated  
**Tech**: Next.js  
**Port**: (varies)

**Current State**:
- ⚠️ Prototype only
- ⚠️ Will merge into unified `interface` package
- ⚠️ Not production-ready

### 5. **composer-sandbox** (NextJS UI - FUTURE)
**Status**: 🔄 Ready for development  
**Tech**: Next.js (ShipFree template)

**Purpose**: Production UI for composer/downloader workflow

---

## 🔧 Current Configuration

### Downloader (.env)
```bash
# Database
DATABASE_URL=postgresql://postgres:postgres@db:5432/subs

# RAGFlow Integration (Composer)
RAGFLOW_ENABLED=true
RAGFLOW_API_URL=http://host.docker.internal:9380
RAGFLOW_API_KEY=ragflow-M2ZjkxZDQwYTBkMDExZjBhMTRhZDYwNz

# Docling Integration
DOCLING_API_URL=http://docling-wrapper:8000

# Caption Processing
RAW_SUBS_ROOT=captions
ALLOWED_LANGS=en
PREFER_AUTO_SUBS=false
STORE_RAW_SUBS=true

# Ingestion Limits
MAX_PLAYLIST_ITEMS=200
INGEST_DELAY_SECONDS=1.5

# ASR Fallback (Optional)
LOCAL_WHISPER_API=http://host.docker.internal:8100/api/transcribe
```

### Docling Wrapper (.env)
```bash
# Core
DOCLING_RAW_DIR=/workspace/raw
DOCLING_OUTPUT_DIR=/workspace/converted

# Punctuation (RECOMMENDED: OpenAI)
PUNCTUATION_ENABLED=true
PUNCTUATION_STRATEGY=openai          # caps_only, transformers, qwen, openai
OPENAI_API_KEY=sk-proj-xxx
OPENAI_MODEL=gpt-3.5-turbo          # Best: fast, cheap, high quality
```

---

## 🎨 Punctuation Strategy (Critical Decision)

### Available Options:

| Strategy | Speed (2000 cues) | Quality | Cost | GPU Required |
|----------|-------------------|---------|------|--------------|
| **openai (gpt-3.5-turbo)** ✅ | ~14 min | ⭐⭐⭐⭐⭐ | $0.012 | No |
| caps_only | 0.04s | ⭐⭐ | $0 | No |
| qwen (1.5B) | ~50 min | ⭐⭐⭐⭐⭐ | $0 | Yes (4GB VRAM) |
| transformers | ~50 min | ⭐⭐⭐⭐ | $0 | Optional |

### **RECOMMENDATION**: Use `openai` with `gpt-3.5-turbo`

**Why:**
- ✅ Fast (14 min vs 50 min for local models)
- ✅ Perfect quality (punctuation, capitalization, acronyms)
- ✅ Extremely cheap ($0.012 per 2000 cues)
- ✅ Works on Contabo VPS (no GPU needed)
- ✅ Ready for production use

**Cost Example**:
- Processing 100 videos (2000 cues each): **$1.20 total**
- vs GPU rental: ~$0.50/hour × multiple hours

---

## 🔗 Current Integration Status

### ✅ Working:
1. **YouTube → downloader**: yt-dlp extracts videos/transcripts
2. **downloader → PostgreSQL**: Metadata storage working
3. **downloader → RAGFlow**: Manual upload tested (config in place)
4. **docling-wrapper**: Standalone punctuation API working

### ⏳ Missing (CRITICAL):
1. **downloader → docling-wrapper**: Automated transcript cleaning
2. **docling-wrapper → RAGFlow**: Direct pipeline integration
3. **End-to-end automation**: One-click YouTube → Knowledge Base

---

## 🚧 What Needs to be Finished

### Phase 1: Complete Pipeline Integration (Priority 1)

#### 1.1 Connect Downloader → Docling Wrapper
**Status**: ⏳ Not started  
**Effort**: 2-4 hours

**Tasks**:
- [ ] Add HTTP client in downloader to call docling-wrapper API
- [ ] Modify transcript processing to send VTT files for punctuation
- [ ] Handle JSON response and store cleaned text
- [ ] Add error handling and retry logic

**Files to Edit**:
- `downloader/api/services/transcript_service.py` (or similar)
- `downloader/api/config.py` (add DOCLING_API_URL)

**API Call Pattern**:
```python
import httpx

# In downloader service
async def clean_transcript(vtt_file_path: str) -> str:
    async with httpx.AsyncClient() as client:
        files = {"file": open(vtt_file_path, "rb")}
        response = await client.post(
            f"{DOCLING_API_URL}/convert",
            files=files
        )
        json_data = response.json()
        cleaned_text = extract_text_from_json(json_data)
        return cleaned_text
```

#### 1.2 Connect Docling → RAGFlow
**Status**: ⏳ Not started  
**Effort**: 2-3 hours

**Tasks**:
- [ ] Add RAGFlow upload in downloader after cleaning
- [ ] Create knowledge base per channel (or topic)
- [ ] Handle document metadata (video ID, title, URL)
- [ ] Test end-to-end flow

**RAGFlow Integration**:
```python
# In downloader service
async def upload_to_ragflow(
    cleaned_text: str,
    metadata: dict
) -> bool:
    # RAGFlow API call
    # Create dataset if not exists
    # Upload document with metadata
    pass
```

#### 1.3 Test End-to-End Workflow
**Status**: ⏳ Not started  
**Effort**: 1-2 hours

**Test Cases**:
- [ ] Single video download → clean → upload
- [ ] Playlist processing (multiple videos)
- [ ] Channel ingestion (respecting MAX_PLAYLIST_ITEMS)
- [ ] Error handling (no captions, API failures)
- [ ] RAGFlow query verification

---

### Phase 2: NextJS UI Development (Priority 2)

#### 2.1 Create composer-sandbox UI
**Status**: 🔄 Ready to start  
**Effort**: 4-8 hours

**Features Needed**:
- [ ] YouTube URL input (video/playlist/channel)
- [ ] Job submission and status tracking
- [ ] Transcript preview (raw vs cleaned)
- [ ] RAGFlow knowledge base browser
- [ ] Download manager (like current Flask UI)

**Tech Stack**:
- Next.js 15+ (ShipFree template)
- Tailwind CSS (dark theme like producer)
- React Hook Form + Zod validation
- Fetch API for downloader backend

**Pages**:
```
composer-sandbox/
  app/
    page.tsx               # Landing page
    ingest/
      page.tsx             # YouTube URL submission
    jobs/
      page.tsx             # Job list and status
      [id]/page.tsx        # Job detail
    knowledge-base/
      page.tsx             # RAGFlow browser
    transcripts/
      page.tsx             # Transcript viewer
```

#### 2.2 Replicate Flask UI Features
**Current Flask UI**:
- URL submission form
- Job status polling
- Download links
- Recent jobs list

**NextJS Equivalent**:
- Modern form with validation
- Real-time status updates (polling or SSE)
- Inline previews
- Job history with filters

---

### Phase 3: Production Migration (Priority 3)

#### 3.1 Migrate to Interface Package
**Status**: ⏳ Future  
**Effort**: 4-6 hours

**Steps**:
- [ ] Copy composer-sandbox to interface package
- [ ] Integrate with other UIs (producer, curator)
- [ ] Unified navigation
- [ ] Shared components and hooks
- [ ] Final testing

---

## 📋 Recommended 2-Day Plan

### Day 1: Pipeline Integration (Backend Focus)

**Morning (4 hours)**:
1. Review downloader codebase (1 hour)
2. Implement downloader → docling-wrapper connection (2 hours)
3. Test transcript cleaning pipeline (1 hour)

**Afternoon (4 hours)**:
4. Implement docling → RAGFlow integration (2 hours)
5. Test end-to-end workflow (1 hour)
6. Fix bugs and edge cases (1 hour)

**End of Day Goal**: YouTube URL → RAGFlow working end-to-end

---

### Day 2: NextJS UI (Frontend Focus)

**Morning (4 hours)**:
1. Set up composer-sandbox (1 hour)
2. Create ingest page (URL submission) (2 hours)
3. Create jobs page (status tracking) (1 hour)

**Afternoon (4 hours)**:
4. Create knowledge base browser (2 hours)
5. Polish UI and add dark theme (1 hour)
6. Test all features (1 hour)

**End of Day Goal**: Production-ready NextJS UI

---

## 🔍 Key Findings from Docs Review

### Strengths:
1. ✅ **Excellent documentation** (20+ docs in downloader)
2. ✅ **Clean architecture** (FastAPI + Flask + PostgreSQL)
3. ✅ **RAGFlow configured** and tested
4. ✅ **Punctuation strategy decided** (OpenAI gpt-3.5-turbo)
5. ✅ **Docker deployment** ready

### Gaps:
1. ⚠️ **No direct downloader → docling integration**
2. ⚠️ **No automated pipeline** (manual steps required)
3. ⚠️ **Flask UI is prototype** (not production-ready)
4. ⚠️ **NextJS UI doesn't exist** yet
5. ⚠️ **End-to-end testing incomplete**

---

## 🎯 Success Criteria

**Definition of Done**:
- [ ] YouTube URL → RAGFlow works with 1 click
- [ ] Cleaned transcripts with proper punctuation
- [ ] Knowledge bases organized by channel/topic
- [ ] NextJS UI matches Flask UI functionality
- [ ] All services running in Docker
- [ ] Documentation updated with integration steps
- [ ] Ready for production deployment (Contabo VPS)

---

## 🛠️ Tools & Access Points

### Current Services:
- **Downloader API**: http://localhost:8000
- **Downloader UI**: http://localhost:8100
- **RAGFlow (Composer)**: http://localhost:9380 (login: admin@ragflow.io / admin)
- **Docling Wrapper**: http://localhost:1421
- **PostgreSQL**: localhost:5432 (postgres/postgres/subs)

### Documentation:
- **Downloader**: `packages/downloader/docs/README.md` (460 lines)
- **Docling**: `packages/docling-wrapper/docs/README.md`
- **RAGFlow**: `packages/composer/docker/README.md`

---

## 💡 Next Actions (Immediate)

1. **Verify Docker services running**:
   ```powershell
   cd packages/downloader
   docker-compose ps
   
   cd ../composer/docker
   docker-compose ps
   
   cd ../../docling-wrapper
   docker ps | Select-String docling
   ```

2. **Review integration code**:
   - Check `downloader/api/services/` for transcript processing
   - Identify where to add docling API call
   - Review RAGFlow upload logic (if exists)

3. **Start Phase 1, Task 1.1**: Connect downloader → docling-wrapper

---

**Status**: Ready to resume development 🚀  
**Confidence**: High (98% complete, clear path forward)  
**Blockers**: None (all services configured)

