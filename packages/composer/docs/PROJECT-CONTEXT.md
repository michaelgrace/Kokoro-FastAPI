# Project Context - Knowledge Base Content Generator

**Project**: YouTube → RAGFlow Knowledge Base → AI Content Generation  
**Status**: Backend Complete (Phases 1-6), Frontend in Progress (Phase 7)  
**Date**: November 10, 2025

---

## Vision

> "Create new and unique content from the knowledge base... synthesizing from multiple sources"

**Goal**: Download YouTube content → Build topic-based knowledge bases → Extract storytelling frameworks → Generate unique synthesized content using RAG + GPT-4.

---

## Architecture Overview

### Core System Flow
```
YouTube URL → yt-dlp → Transcript → Enhance → RAGFlow Dataset
                                                    ↓
                                              Knowledge Base
                                                    ↓
                                    ┌───────────────┴───────────────┐
                                    ↓                               ↓
                           Extract Frameworks              Generate Content
                           (GPT-4o-mini)                   (RAGFlow + GPT-4o-mini)
                                    ↓                               ↓
                           Pattern Library              Unique Synthesized Scripts
```

### Technology Stack
- **Backend**: FastAPI (Python 3.12)
- **Database**: PostgreSQL 16
- **Vector Store**: RAGFlow (Elasticsearch-based)
- **AI Models**: 
  - GPT-4o-mini for framework extraction ($0.15/1M input, $0.60/1M output)
  - GPT-4o-mini for content generation
  - OpenAI Whisper for transcription (fallback when no subtitles)
- **Deployment**: 100% Docker containers

### Key Design Decisions

**Transcript Source Priority**:
1. YouTube auto-generated subtitles (preferred - free, clean)
2. OpenAI Whisper API (fallback - $0.006/min)
3. Local Whisper model (future - slower but free)

**Knowledge Base Organization**: Topic-based datasets
- Multiple channels on same topic → single KB
- Example: 3 quantum physics channels → "Quantum Physics" KB
- Enables cross-source synthesis and diverse perspectives

**Network Configuration** (Lesson Learned):
- RAGFlow integration: `extra_hosts: ragflow-server:host-gateway`
- Retry logic: 3 attempts, exponential backoff (1s, 2s, 4s)
- 10-second timeout for fast failure
- **Why**: External networks break on rebuilds, host-gateway is persistent

**Port Standardization**:
- API: 58000 (consistent with monorepo pattern)
- UI: 58100

---

## Development Completed (Phases 1-6)

---

## Phase 5: Framework Extraction (Completed November 10, 2025)

### Goal
Extract reusable storytelling patterns from video transcripts using GPT-4o-mini for content generation.

### Implementation
**Service**: `framework_extraction.py` (380 lines)
- **Model**: GPT-4o-mini ($0.15/1M input, $0.60/1M output)
- **Categories**: Hook, Structure, Technique, Style
- **Pattern Recognition**: Few-shot learning with JSON schema validation
- **Deduplication**: Check by name + KB before storing to prevent duplicates
- **Usage Tracking**: Track framework applications for popularity ranking

**Prompt Design**:
```python
# Few-shot examples teach GPT-4 to recognize patterns:
# Example 1: "Awakening Contrast Hook" - Contrasting familiar feelings with transformation
# Example 2: "Cycle Completion Structure" - Past → lessons → new beginning
# Output: JSON with name, category, pattern, examples
```

**API Endpoints**:
- `POST /videos/{video_id}/extract-frameworks` - Extract from single video
- `POST /knowledge-bases/{kb_id}/extract-frameworks` - Extract from all KB videos
- `GET /knowledge-bases/{kb_id}/frameworks` - List frameworks with filters (category, min_usage)

### Results
**Test Video**: J1lc_8iMPi0 (spiritual awakening content, 11 chunks)

**Extracted Frameworks** (4 total):
1. **Awakening Contrast Hook** (Hook)
   - Pattern: Contrasting familiar feelings with profound transformation
   - Example: "You think it's just a good day, but it's your soul waking up"
   
2. **Collective Resonance Style** (Style)
   - Pattern: Inclusive, conversational "we" language
   - Example: "We've all felt that sudden shift..."
   
3. **Cycle Completion Structure** (Structure)
   - Pattern: Past experiences → lessons learned → new beginning
   - Example: "That old version of you had to break..."
   
4. **Living Codes Technique** (Technique)
   - Pattern: Complex spiritual ideas as metaphorical "activation codes"
   - Example: "Your body remembers the frequency..."

**Performance**:
- **Cost**: $0.000828 per video extraction
- **Tokens**: 3,587 total (input + output)
- **Quality**: High coherence, actionable patterns with clear examples
- **Speed**: ~2-3 seconds per video

**Database Storage**:
```sql
frameworks (
  id, kb_id, name, category, pattern, examples (JSON),
  usage_count, created_at, updated_at
)
```

---

## Phase 6: Content Generation (Completed November 10, 2025)

### Goal
Generate new scripts by combining RAGFlow knowledge retrieval + extracted frameworks + GPT-4o-mini synthesis.

### Implementation
**Service**: `content_generation.py` (390 lines)

**Architecture**:
1. **Chunk Retrieval**: RAGFlow query OR direct DB fallback
2. **Framework Selection**: User-provided list OR auto-select top 3 by usage_count
3. **GPT-4 Synthesis**: Apply frameworks to chunks, generate structured script
4. **Storage**: Save with cost tracking and metadata

**RAGFlow Integration**:
```python
if kb.ragflow_dataset_id:
    # Query RAGFlow for semantically relevant chunks
    ragflow_results = self.ragflow_client.query(kb.ragflow_dataset_id, topic, top_k=10)
else:
    # Fallback: Direct DB query by keyword match
    chunks = db.query(TranscriptChunk).filter(text.contains(topic)).limit(10)
```

**Framework Auto-Selection**:
```python
# If no frameworks specified, use top 3 most-used
frameworks = db.query(Framework)\
    .filter(Framework.kb_id == kb_id)\
    .order_by(desc(Framework.usage_count))\
    .limit(3)
```

**Prompt Design**:
```python
prompt = f"""You are a content creator synthesizing new material from existing knowledge.

Topic: {topic}
Target Length: {target_length} words

Apply these storytelling frameworks:
{framework_descriptions}  # Name, pattern, examples for each

Source Material:
{chunk_content}  # Retrieved from RAGFlow/DB

Generate a complete script with:
- Engaging hook using framework patterns
- Well-structured main content
- Strong conclusion
- Key takeaways

Return JSON:
{{
  "title": "...",
  "hook": "Opening paragraph using framework patterns",
  "main_content": "Body of script...",
  "conclusion": "Closing paragraph...",
  "frameworks_used": ["Framework 1", "Framework 2"],
  "estimated_duration_seconds": 180,
  "key_points": ["point 1", "point 2", "point 3"]
}}
"""
```

**Structured Output**:
```python
class GeneratedScript:
    id: UUID
    kb_id: UUID
    title: str
    content: JSON  # Full structured content (title, hook, main, conclusion, key_points)
    topic: str
    word_count: int
    estimated_duration_sec: int
    frameworks_used: JSON  # List of framework names applied
    tokens_used: int
    actual_cost_usd: Decimal
    created_at: datetime
```

**API Endpoints**:
- `POST /knowledge-bases/{kb_id}/generate` - Generate new script
  - Request: `{topic, target_length, framework_ids (optional), model}`
  - Response: `{script_id, status, script_data, metadata}`
- `GET /knowledge-bases/{kb_id}/scripts` - List generated scripts (paginated)
- `GET /knowledge-bases/scripts/{script_id}` - Get full script details

### Results
**Test Generation**: Topic "Spiritual awakening and personal transformation"

**Input Parameters**:
- Topic: "Spiritual awakening and personal transformation"
- Target length: 500 words
- Frameworks: Auto-selected top 3 by usage
- Model: GPT-4o-mini

**Generated Script Output**:
```json
{
  "title": "Awakening to Your True Self: A Journey of Transformation",
  "hook": "Have you ever felt like you were living on autopilot, going through the motions of life without truly feeling alive? That sudden shift you experience—when the mundane becomes magical—is your soul waking up. You think it's just a good day, but it's the universe inviting you to step into your true self.",
  "main_content": "Spiritual awakening is not a destination; it's a continuous journey of self-discovery... [323 words total]",
  "conclusion": "As you embark on this journey, remember that every step you take is a step towards your authentic self. Embrace the discomfort, celebrate the breakthroughs, and trust that the universe is guiding you home.",
  "key_points": [
    "Spiritual awakening is a journey of continuous self-discovery",
    "Embracing discomfort is essential for growth",
    "Community and connection enhance the awakening experience"
  ],
  "frameworks_used": [
    "Awakening Contrast Hook",
    "Cycle Completion Structure", 
    "Living Codes Technique"
  ]
}
```

**Performance**:
- **Word Count**: 323 words (target: 500)
- **Cost**: $0.000482 per script
- **Tokens**: 1,716 total (input + output)
- **Quality**: Coherent narrative, engaging hook, structured flow, strong conclusion
- **Frameworks Applied**: 3 (auto-selected by usage_count)
- **Speed**: ~3-4 seconds generation time

**Cost Analysis**:
- Framework extraction: $0.000828 per video (one-time)
- Content generation: $0.000482 per script (ongoing)
- **Example**: 10 videos → $0.00828 extraction + 20 scripts → $0.00964 = **$0.01792 total for 20 unique scripts**

---

## Current Architecture (November 10, 2025)

### Database Schema (7 Models)
1. **KnowledgeBase** - KB metadata, RAGFlow dataset ID, statistics
2. **KBVideo** - Many-to-many KB↔Video with processing flags
3. **Video** - Video metadata, transcripts, job references
4. **TranscriptChunk** - Chunked text with timestamps, hash, duplicate tracking
5. **Framework** - Extracted storytelling patterns with usage tracking
6. **GeneratedScript** - AI-generated content with cost/token tracking
7. **Job** - Download/processing job queue

### Services (4 Complete)
1. **chunking.py** (440 lines) - Multi-format transcript chunking (duration/word-based)
2. **deduplication.py** (400 lines) - 3-tier dedup (exact, fuzzy, semantic)
3. **framework_extraction.py** (380 lines) - GPT-4 pattern recognition
4. **content_generation.py** (390 lines) - RAGFlow + GPT script synthesis

### API Endpoints (33 Total)
- **Knowledge Bases** (14): CRUD, stats, video management, framework extraction/list, script generation/list/get
- **Videos** (12): List, details, transcripts, chunking, deduplication, framework extraction
- **Jobs** (3): Submit, status, cancel
- **Deduplication** (2): KB processing, statistics
- **Health** (1): API status
- **Processing** (1): Batch KB video processing

### Test Data Available
- **1 Knowledge Base**: "Spiritual Awakening Content"
- **2 Videos**: J1lc_8iMPi0 (11 chunks), dQw4w9WgXcQ (2 chunks)
- **13 Unique Chunks** (after deduplication)
- **4 Frameworks**: Awakening Contrast Hook, Collective Resonance Style, Cycle Completion Structure, Living Codes Technique
- **1 Generated Script**: 323 words, 3 frameworks applied, $0.000482 cost

---

## Next Phase: Frontend Implementation (Phase 7)

### Critical Gap Identified (November 10, 2025)
**Backend-Frontend Coverage**: Only 7 of 33 endpoints (21%) exposed in UI

**Major Gaps**:
- ❌ **Knowledge Base Management** (14 endpoints) - ZERO UI
- ❌ **Framework System** (3 endpoints) - ZERO UI
- ❌ **Content Generation** (3 endpoints) - ZERO UI ⚠️ **CORE FEATURE**
- ❌ **Chunking/Deduplication** (4 endpoints) - ZERO UI
- ✅ **Jobs** (3 endpoints) - Full UI coverage
- ⚠️ **Videos** (5 of 12 endpoints) - Partial UI coverage

**See**: `docs/BACKEND-FRONTEND-AUDIT.md` for complete analysis

### Planned Phase 7 Scope (7-9 hours)
**Priority 1**: Content Generation UI (4-5 hours)
- Generation form (topic, length, frameworks, model)
- Script display/preview (title, hook, content, conclusion, key points)
- Script library (list, filter, view, export)
- Cost and metadata visibility

**Priority 2**: Knowledge Base Management UI (3-4 hours)
- KB dashboard (list, create, edit, delete)
- KB detail page with statistics
- Video association (add/remove)
- Quick actions (generate, extract frameworks)

**Phase 8 Candidates** (defer if time-constrained):
- Framework Browser (2-3 hours)
- Deduplication Dashboard (2 hours)
- Video detail pages (1-2 hours)

### User Decision Points Before Phase 7
1. **Primary use case**: Generate many scripts OR curate frameworks first?
2. **Batch generation**: One script at a time OR multiple variations?
3. **Script editing**: Use as-is OR edit before export?
4. **Export formats**: Plain text sufficient OR need Markdown/PDF?
5. **Mobile access**: Desktop only OR responsive design needed?

---

## Next Phase: Refinement & Stabilization (Deferred)

### Previous Immediate Goals (October 4, 2025)
1. ~~**Topic Support**: Add `topic` field to job schema~~ (Superseded by KB system)
2. ~~**Topic Dashboard**: Visibility into knowledge bases~~ (Now Phase 7)
3. ~~**Batch Import**: Submit multiple channels to one topic~~ (Works via KB video association)
4. ~~**Testing**: 3 quantum channels → 1 unified dataset~~ (KB supports this)

### Future Cleanup/Stabilization Tasks
- Error handling improvements
- Logging standardization
- Test coverage expansion
- Performance monitoring
- Documentation maintenance

---

## Phase 7: Frontend UI Implementation (In Progress - November 10, 2025)

### UI Architecture

**Layout**: Sidebar navigation + main content area

**Pages** (4 main + 1 collapsible):
1. **📥 Jobs** - Download/transcription queue (keep existing design)
2. **📚 Knowledge Bases** - Create/manage KBs, view stats, organize videos
3. **🎬 Videos** - Browse all videos, add to KBs, view details
4. **🧠 AI Studio** - Content generation + framework library
5. **⚙️ Stats & Settings** - API costs, dedup stats, config (bottom collapsible)

### Key UX Patterns

**KB Detail Page** → 3 Tabs:
- Videos: Add/remove videos from KB
- Frameworks: Browse extracted frameworks (compact list)
- Scripts: View generated content (grid with previews)

**AI Studio** → Content creation workspace:
- Generation form (topic, length, framework selection)
- Generated scripts grid (card layout)
- Framework library tab (browse/filter/use)

**Modals** for full-content views:
- Script detail (full text + metadata + export)
- Framework detail (pattern + examples)

**Slide-ins** for quick actions:
- Add video to KB
- Edit KB metadata

### Implementation Plan (9 hours)
1. **Phase 7a**: Sidebar + KB grid (3h)
2. **Phase 7b**: AI Studio + generation (3h)
3. **Phase 7c**: KB detail with 3 tabs (2h)
4. **Phase 7d**: Framework library + stats (1h)

**See**: `docs/BACKEND-FRONTEND-AUDIT.md` for complete endpoint mapping and gap analysis

---

## Reference Documents

**Planning & Architecture**:
- `docs/BACKEND-FRONTEND-AUDIT.md` - Complete endpoint inventory, gap analysis, Phase 7 scope
- `docs/UX-DESIGN-PLAN.md` (to be created) - Detailed wireframes and component specs

**Session History**:
- `docs/sessions/SESSION-SUMMARY-20251110.md` - Phases 5-6 implementation

**Quick Reference**:
- **API Endpoints**: 33 total (14 KB, 12 videos, 3 jobs, 2 dedup, 1 health, 1 processing)
- **Database Models**: 7 (KnowledgeBase, KBVideo, Video, TranscriptChunk, Framework, GeneratedScript, Job)
- **Services**: 4 (chunking, deduplication, framework_extraction, content_generation)
- **Costs**: ~$0.0008/video (framework extraction), ~$0.0005/script (content generation)

---

**The system works. Now we make it powerful and polished.** 🚀
