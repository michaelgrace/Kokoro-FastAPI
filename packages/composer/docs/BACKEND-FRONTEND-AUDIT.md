# Backend-Frontend Alignment Audit

**Date**: November 10, 2025, 7:00 PM Pacific  
**Context**: Comprehensive audit after completing Phases 1-6 (6 of 7 complete)  
**Purpose**: Validate backend-frontend alignment before Phase 7 frontend implementation

---

## Executive Summary

### Critical Findings 🚨

**MAJOR GAPS IDENTIFIED** - Backend capabilities with NO frontend exposure:

1. **Knowledge Base Management** (12 endpoints) - **ZERO UI**
2. **Framework System** (3 endpoints) - **ZERO UI**  
3. **Content Generation** (3 endpoints) - **ZERO UI** ⚠️ **MOST CRITICAL**
4. **Transcript Chunking** (2 endpoints) - **ZERO UI**
5. **Deduplication** (4 endpoints) - **ZERO UI**

**Current Frontend**: Basic video download/transcription UI only (7 endpoints exposed of 33 total)

**Impact**: ~79% of backend functionality is inaccessible to users (26 of 33 endpoints unused)

---

## Complete Endpoint Inventory

### Backend: 33 Total Endpoints (FastAPI)

#### 1. Knowledge Bases (14 endpoints) - **NO UI**
| Method | Endpoint | Description | Frontend Route | Status |
|--------|----------|-------------|----------------|--------|
| POST | `/knowledge-bases` | Create KB | ❌ NONE | **MISSING** |
| GET | `/knowledge-bases` | List KBs (paginated) | ❌ NONE | **MISSING** |
| GET | `/knowledge-bases/{kb_id}` | Get KB details | ❌ NONE | **MISSING** |
| PUT | `/knowledge-bases/{kb_id}` | Update KB | ❌ NONE | **MISSING** |
| DELETE | `/knowledge-bases/{kb_id}` | Delete KB | ❌ NONE | **MISSING** |
| GET | `/knowledge-bases/{kb_id}/stats` | Get KB statistics | ❌ NONE | **MISSING** |
| POST | `/knowledge-bases/{kb_id}/videos` | Add video to KB | ❌ NONE | **MISSING** |
| GET | `/knowledge-bases/{kb_id}/videos` | List KB videos | ❌ NONE | **MISSING** |
| DELETE | `/knowledge-bases/{kb_id}/videos/{video_id}` | Remove video from KB | ❌ NONE | **MISSING** |
| POST | `/knowledge-bases/{kb_id}/extract-frameworks` | Extract frameworks | ❌ NONE | **MISSING** |
| GET | `/knowledge-bases/{kb_id}/frameworks` | List frameworks (filters) | ❌ NONE | **MISSING** |
| POST | `/knowledge-bases/{kb_id}/generate` | **Generate script** | ❌ NONE | **CRITICAL MISSING** |
| GET | `/knowledge-bases/{kb_id}/scripts` | List generated scripts | ❌ NONE | **CRITICAL MISSING** |
| GET | `/knowledge-bases/scripts/{script_id}` | Get script details | ❌ NONE | **CRITICAL MISSING** |

#### 2. Videos (12 endpoints) - **PARTIAL UI** (5 of 12 exposed)
| Method | Endpoint | Description | Frontend Route | Status |
|--------|----------|-------------|----------------|--------|
| GET | `/videos` | List videos | `/videos-proxy` | ✅ **MAPPED** |
| GET | `/videos/{video_id}` | Get video details | ❌ NONE | **MISSING** |
| GET | `/videos/{video_id}/srt` | Download SRT | `/srt-proxy` | ✅ **MAPPED** |
| GET | `/videos/{video_id}/transcript` | Download transcript | `/transcript-proxy` | ✅ **MAPPED** |
| POST | `/videos/{video_id}/transcribe` | Generate transcript | `/videos-proxy/transcribe` | ✅ **MAPPED** |
| GET | `/videos/missing/subtitles` | List videos without subs | ❌ NONE | **MISSING** |
| GET | `/videos/{video_id}/duplicates` | Get duplicate info | ❌ NONE | **MISSING** |
| GET | `/videos/duplicates/summary` | Duplicate summary | ❌ NONE | **MISSING** |
| GET | `/videos/duplicates/cross-channel` | Cross-channel dupes | ❌ NONE | **MISSING** |
| POST | `/videos/{video_id}/chunks` | Chunk transcript | ❌ NONE | **MISSING** |
| POST | `/videos/{video_id}/deduplicate` | Deduplicate chunks | ❌ NONE | **MISSING** |
| POST | `/videos/{video_id}/extract-frameworks` | Extract frameworks | ❌ NONE | **MISSING** |

#### 3. Jobs (3 endpoints) - **FULL UI** ✅
| Method | Endpoint | Description | Frontend Route | Status |
|--------|----------|-------------|----------------|--------|
| POST | `/jobs` | Submit download job | `/jobs-proxy` (POST) | ✅ **MAPPED** |
| GET | `/jobs/{job_id}` | Get job status | `/jobs-proxy/{job_id}` (GET) | ✅ **MAPPED** |
| POST | `/jobs/{job_id}/cancel` | Cancel job | `/jobs-proxy/{job_id}/cancel` (POST) | ✅ **MAPPED** |

#### 4. Deduplication (2 endpoints) - **NO UI**
| Method | Endpoint | Description | Frontend Route | Status |
|--------|----------|-------------|----------------|--------|
| POST | `/knowledge-bases/{kb_id}/deduplicate` | Deduplicate KB | ❌ NONE | **MISSING** |
| GET | `/knowledge-bases/{kb_id}/deduplication-stats` | Dedup stats | ❌ NONE | **MISSING** |

#### 5. Health (1 endpoint) - **PARTIAL UI**
| Method | Endpoint | Description | Frontend Route | Status |
|--------|----------|-------------|----------------|--------|
| GET | `/health` | API health check | Used internally | ⚠️ **NO USER UI** |

#### 6. KB Processing (1 endpoint) - **NO UI**
| Method | Endpoint | Description | Frontend Route | Status |
|--------|----------|-------------|----------------|--------|
| POST | `/knowledge-bases/{kb_id}/process-videos` | Process all KB videos | ❌ NONE | **MISSING** |

---

## Gap Analysis by Feature Area

### 1. **Content Generation** (CRITICAL - Core Value Proposition) 🚨

**Backend Capability**:
- Generate new scripts from KB using RAGFlow + GPT-4o-mini
- Apply extracted frameworks to content
- Structured output (title, hook, content, conclusion, key points)
- Cost tracking ($0.000482 per script tested)
- Script library with pagination

**Frontend Status**: **COMPLETELY MISSING**

**User Impact**: 
- **Cannot use the primary feature** - content generation from knowledge bases
- All framework extraction work is invisible
- Generated scripts are inaccessible
- No way to apply frameworks or see their value

**What's Needed** (Phase 7 Priority 1):
1. **Content Generation Form**:
   - Topic input field
   - Target length slider (50-2000 words)
   - Framework selection (checkboxes with auto-select option)
   - Model selector (gpt-4o-mini default)
   - Generate button
   
2. **Script Preview/Display**:
   - Title, hook, main content, conclusion
   - Key points list
   - Applied frameworks list
   - Metadata (word count, cost, tokens, timestamp)
   
3. **Script Library**:
   - Grid/list view of all generated scripts
   - Filter by KB, date, frameworks used
   - Sort by date, word count, cost
   - View full script modal
   - Export options (copy, download as .txt/.md)

**Estimated Effort**: 4-5 hours

---

### 2. **Knowledge Base Management** (CRITICAL - Foundation)

**Backend Capability**:
- CRUD operations for KBs
- Rich statistics (video count, chunk count, framework count, total words, duration)
- Video association (add/remove videos from KBs)
- RAGFlow dataset integration

**Frontend Status**: **COMPLETELY MISSING**

**User Impact**:
- Cannot create or manage knowledge bases
- Cannot see which videos belong to which KBs
- Cannot view KB statistics (what's in the KB?)
- Cannot organize content by topic

**What's Needed** (Phase 7 Priority 2):
1. **KB Dashboard**:
   - List all KBs with stats cards
   - Create new KB button
   - Edit/delete KB actions
   
2. **KB Detail Page**:
   - KB metadata (name, description, created date)
   - Statistics visualization (charts):
     - Video count
     - Total words indexed
     - Total duration
     - Framework count
     - Generated script count
   - Video list (with add/remove)
   - Quick actions:
     - Extract frameworks button
     - Generate content button
     - View frameworks button
   
3. **KB Creation Form**:
   - Name input
   - Description textarea
   - RAGFlow dataset selection (optional)
   - Create button

**Estimated Effort**: 3-4 hours

---

### 3. **Framework System** (HIGH VALUE)

**Backend Capability**:
- Extract storytelling patterns from videos using GPT-4o-mini
- Categorize (Hook, Structure, Technique, Style)
- Store examples with pattern descriptions
- Track usage count
- Filter by category, KB, min usage

**Frontend Status**: **COMPLETELY MISSING**

**User Impact**:
- Cannot see extracted frameworks
- Cannot browse framework library
- Cannot understand what patterns are available
- Cannot manually select frameworks for content generation

**What's Needed** (Phase 7 Priority 3):
1. **Framework Browser**:
   - Grid/card layout with framework cards
   - Each card shows:
     - Framework name
     - Category badge
     - Pattern description (truncated)
     - Usage count
     - Example snippet
   - Filters:
     - By category (Hook/Structure/Technique/Style)
     - By KB
     - By min usage count
   - Sort by: name, category, usage count
   
2. **Framework Detail Modal**:
   - Full name and description
   - Complete pattern explanation
   - All examples
   - Usage count and history
   - "Use in generation" button
   
3. **Framework Extraction Trigger**:
   - Button on KB detail page
   - "Extract Frameworks from All Videos"
   - Progress indicator
   - Results summary (X frameworks found, Y new, Z updated)

**Estimated Effort**: 2-3 hours

---

### 4. **Transcript Chunking & Deduplication** (MODERATE VALUE)

**Backend Capability**:
- Chunk transcripts by duration (30s default) or word count
- Preserve timestamps for each chunk
- 3-tier deduplication (exact match, fuzzy, semantic)
- Track duplicate relationships
- Statistics (unique chunks, duplicate count, space saved)

**Frontend Status**: **COMPLETELY MISSING**

**User Impact**:
- Cannot trigger chunking manually
- Cannot see chunk breakdown
- Cannot view deduplication results
- Cannot understand how much duplicate content exists

**What's Needed** (Phase 7 Priority 4):
1. **Chunking Control** (Optional - can be automatic):
   - Button on video detail page
   - "Chunk Transcript" with options:
     - Duration-based (default 30s)
     - Word count-based (default 100 words)
   - Progress indicator
   - Results: "Created X chunks"
   
2. **Deduplication Dashboard**:
   - KB-level stats:
     - Total chunks
     - Unique chunks
     - Duplicate chunks
     - Space saved (%)
   - Video-level duplicates:
     - List videos with duplicate content
     - Show which chunks are duplicates
   - Cross-video duplicates:
     - Which videos share content
     - Common chunk count
   
3. **Deduplication Trigger**:
   - Button on KB detail page
   - "Deduplicate All Chunks"
   - Progress indicator
   - Results summary

**Estimated Effort**: 2 hours (can be Phase 8 if time-constrained)

---

### 5. **Video Management Enhancements** (LOW VALUE - Nice to Have)

**Backend Capability**:
- Get single video details
- List videos without subtitles
- Duplicate video detection (cross-channel)
- Duplicate summary statistics

**Frontend Status**: **PARTIAL** (basic list exists)

**User Impact**: 
- Current UI shows video list but limited detail
- No duplicate detection visibility
- No filtering by subtitle availability

**What's Needed** (Phase 7 Priority 5 - Optional):
1. **Video Detail Page**:
   - Full metadata display
   - Transcript preview
   - Chunk list
   - Framework extraction status
   - Associated KBs list
   
2. **Advanced Filtering**:
   - Videos without subtitles
   - Videos with duplicates
   - Videos by duration/word count
   
3. **Duplicate Detection UI**:
   - Highlight duplicate videos
   - Show cross-channel duplicates
   - Deduplication suggestions

**Estimated Effort**: 1-2 hours (Phase 8 candidate)

---

## Frontend Coverage Summary

### Current Frontend (`ui/app.py`) - 7 Endpoints Exposed

**What Exists** ✅:
- Home page with job creation form
- Video list table with live updates
- Job status polling (queued → running → success/error)
- Transcript download link
- Generate transcript button (triggers Whisper job)
- Job cancellation
- Real-time status badges

**What's Good**:
- Clean, modern CSS (`static/css/modern.css`)
- Real-time polling without refresh
- Good UX for video download workflow
- Error handling and status display

**What's Missing** ❌:
- 26 of 33 backend endpoints (79%) have no UI
- Entire Knowledge Base system invisible
- Framework system invisible
- Content generation (THE CORE FEATURE) invisible
- Chunking/deduplication invisible

---

## Phase 7 Revised Scope & Priorities

### Original Estimate: 6-8 hours
### Revised Estimate: 10-12 hours (based on gaps)

### Priority 1: Content Generation UI (MUST HAVE) - 4-5 hours
**Why**: This is the core value proposition. Without this, the system is just a downloader.

**Components**:
1. Content generation form (topic, length, frameworks)
2. Script display/preview
3. Script library (list, filter, view)
4. Export functionality

**Success Criteria**:
- User can generate a script from any KB
- User can view all generated scripts
- User can export scripts
- Cost and metadata visible

---

### Priority 2: Knowledge Base Dashboard (MUST HAVE) - 3-4 hours
**Why**: Users need to create and manage KBs to use content generation.

**Components**:
1. KB list/grid view
2. Create KB form
3. KB detail page with stats
4. Video association management
5. Quick action buttons (generate, extract frameworks)

**Success Criteria**:
- User can create new KB
- User can add videos to KB
- User can see KB statistics
- User can trigger framework extraction
- User can navigate to content generation from KB

---

### Priority 3: Framework Browser (SHOULD HAVE) - 2-3 hours
**Why**: Users need to understand what frameworks exist to use them effectively.

**Components**:
1. Framework grid/card layout
2. Filter by category, KB, usage
3. Framework detail modal
4. Link to content generation

**Success Criteria**:
- User can browse all frameworks
- User can filter by category
- User can view framework details
- User can select frameworks for generation

---

### Priority 4: Deduplication Dashboard (NICE TO HAVE) - 2 hours
**Why**: Visibility into duplicate content, can be automated.

**Components**:
1. KB-level dedup stats
2. Duplicate chunk list
3. Trigger deduplication button

**Success Criteria**:
- User can see duplicate statistics
- User can manually trigger deduplication
- (Can be Phase 8 if time-constrained)

---

### Priority 5: Video Enhancements (PHASE 8) - 1-2 hours
**Why**: Current video list is functional, these are polish items.

**Components**:
1. Video detail page
2. Advanced filtering
3. Duplicate detection UI

**Success Criteria**:
- Move to Phase 8 unless extra time

---

## Recommended Phase 7 Implementation Plan

### Session 1: KB Management (3-4 hours)
1. Create KB dashboard route (`/knowledge-bases`)
2. KB list with stats cards
3. Create KB form modal
4. KB detail page (`/kb/{kb_id}`)
5. Video association (add/remove videos)
6. API integration (fetch, create, update, delete KBs)

**Deliverable**: User can create and manage KBs

---

### Session 2: Content Generation (4-5 hours)
1. Add "Generate Content" button to KB detail page
2. Content generation form modal:
   - Topic input
   - Length slider
   - Framework selection (checkboxes)
   - Model selector
   - Generate button
3. Script generation API call with loading state
4. Script display/preview:
   - Title, hook, content, conclusion
   - Key points list
   - Applied frameworks
   - Metadata (cost, tokens, word count)
5. Script library route (`/kb/{kb_id}/scripts`)
6. Script list with filters (date, cost, word count)
7. Script detail modal with export

**Deliverable**: User can generate and view scripts

---

### Session 3: Framework Browser (2-3 hours)
1. Framework browser route (`/kb/{kb_id}/frameworks`)
2. Framework card grid
3. Filter controls (category, KB, min usage)
4. Framework detail modal
5. "Extract Frameworks" button on KB detail page
6. Framework extraction progress indicator

**Deliverable**: User can browse and extract frameworks

---

### Session 4 (Optional): Deduplication + Polish (2 hours)
1. Dedup stats on KB detail page
2. "Deduplicate" button with progress
3. UI polish and bug fixes
4. Documentation updates

**Deliverable**: Deduplication visible, UI polished

---

## Gaps Beyond Phase 7 (Future Enhancements)

### Backend Missing Features (Would Add Value)

1. **Script Versioning** (Medium Priority)
   - Track edits to generated scripts
   - Version history
   - Compare versions
   - Rollback capability
   
2. **Framework Templates** (Medium Priority)
   - Pre-built framework sets for common use cases
   - "YouTube Hook Templates"
   - "Storytelling Structures"
   - One-click apply template
   
3. **Batch Generation** (High Priority)
   - Generate multiple script variations from one topic
   - Different framework combinations
   - A/B testing
   - Bulk export
   
4. **Cost Dashboard** (Low Priority)
   - Visualize API spend over time
   - Cost by KB, by model
   - Budget alerts
   - Monthly spend reports
   
5. **Quality Scoring** (Medium Priority)
   - Rate generated scripts (1-5 stars)
   - Track quality over time
   - Identify best frameworks
   - Improve prompts based on feedback
   
6. **Export Enhancements** (Low Priority)
   - PDF export with formatting
   - DOCX export
   - Markdown export
   - Batch export (zip file)
   
7. **Search Across All Content** (Medium Priority)
   - Full-text search across:
     - Video transcripts
     - Chunks
     - Frameworks
     - Generated scripts
   - Semantic search
   - Filters by content type
   
8. **Scheduling/Automation** (Low Priority)
   - Schedule framework extraction
   - Auto-generate scripts on new videos
   - Batch processing queue
   - Notification system
   
9. **RAGFlow Query Interface** (Medium Priority)
   - Direct query to RAGFlow from UI
   - Show retrieved chunks
   - Relevance scores
   - Test/debug RAG retrieval
   
10. **Analytics Dashboard** (Low Priority)
    - KB growth over time
    - Most used frameworks
    - Content generation trends
    - Cost trends
    - Video/chunk distribution

---

### UI/UX Improvements (Polish)

1. **Better Loading States**
   - Skeleton screens
   - Progress bars with ETA
   - Loading animations
   
2. **Toast Notifications**
   - Success/error toasts
   - Non-blocking feedback
   - Action history
   
3. **Dark Mode**
   - Toggle dark/light theme
   - Persistent preference
   
4. **Mobile Responsive**
   - Current UI is desktop-focused
   - Responsive grid layouts
   - Mobile-friendly forms
   
5. **Keyboard Shortcuts**
   - Power user features
   - `Ctrl+K` command palette
   - Quick actions
   
6. **Drag & Drop**
   - Reorder videos in KB
   - Drag videos between KBs
   - Batch operations
   
7. **Bulk Actions**
   - Select multiple videos
   - Batch add to KB
   - Batch framework extraction
   
8. **Rich Text Editor**
   - Edit generated scripts inline
   - Formatting toolbar
   - Real-time preview
   
9. **Visualization**
   - Charts for KB stats
   - Framework usage graphs
   - Cost trends over time
   
10. **Help & Onboarding**
    - Tooltips
    - First-time user guide
    - Feature discovery

---

## Strategic Recommendations

### For Phase 7 Implementation

**Recommendation 1: Focus on Priorities 1-2 ONLY (7-9 hours)**
- **Content Generation UI** (4-5 hours)
- **KB Management** (3-4 hours)
- **Skip** Framework Browser initially (can manually copy framework IDs)
- **Skip** Deduplication UI initially (runs automatically)

**Why**: 
- Gets core value proposition (content generation) to users FAST
- KB management is prerequisite for content generation
- Frameworks can be referenced by ID initially (power user acceptable)
- Deduplication is automatic, UI is just visibility

**Result**: MVP frontend in 7-9 hours (within original 6-8 estimate with small buffer)

---

**Recommendation 2: Implement Framework Browser in Phase 8 (2-3 hours)**
- After users have generated some scripts
- Understand which frameworks are valuable
- Can iterate on framework display based on real usage

**Why**:
- Framework selection can be "auto-select top 3" initially (works well)
- Users don't need to browse frameworks to generate content
- Better to ship content generation sooner

---

**Recommendation 3: Add Bulk Generation Feature (NEW - 2 hours)**
**What**: Generate multiple script variations from one topic
**Why**: 
- High value for content creators (A/B testing)
- Leverages existing content generation
- Minimal new code (loop + UI)

**Implementation**:
```python
# New endpoint: POST /knowledge-bases/{kb_id}/generate-batch
{
  "topic": "Quantum entanglement",
  "variations": 3,  # Generate 3 different scripts
  "target_length": 500,
  "framework_strategy": "rotate"  # Use different frameworks each time
}

# Returns:
{
  "scripts": [
    {"script_id": "...", "frameworks_used": ["Hook-A", "Structure-B"]},
    {"script_id": "...", "frameworks_used": ["Hook-C", "Style-D"]},
    {"script_id": "...", "frameworks_used": ["Technique-E", "Structure-F"]}
  ],
  "total_cost": 0.00144
}
```

**User Value**:
- Try different framework combinations
- Pick best script from variations
- Faster content creation workflow

---

**Recommendation 4: Add Simple Script Editing (1-2 hours)**
**What**: Allow inline editing of generated scripts before export
**Why**:
- Generated scripts are 80% there, need refinement
- Copy-paste to external editor is friction
- Simple textarea edit + save is sufficient

**Implementation**:
```javascript
// Script detail modal
<div class="script-display">
  <h3 id="script-title" contenteditable="true">{title}</h3>
  <textarea id="script-content">{main_content}</textarea>
  <button onclick="saveEdits()">Save Changes</button>
</div>
```

**User Value**:
- Refine AI output without leaving UI
- Quick tweaks before export
- Track editing history (version field)

---

**Recommendation 5: Add Export Formats (30 minutes)**
**What**: Export scripts as .txt, .md, or copy to clipboard
**Why**:
- Users need to get content out of system
- Multiple formats for different workflows
- Trivial to implement

**Implementation**:
```javascript
function exportScript(format) {
  const content = generateExportContent(format); // .txt, .md, .pdf
  downloadFile(`script-${scriptId}.${format}`, content);
}
```

**Formats**:
- `.txt` - Plain text (hook, content, conclusion separated)
- `.md` - Markdown with headers and formatting
- Copy to clipboard (JSON or formatted text)

---

### Questions for User Before Phase 7

**Q1: Primary Use Case?**
- Will you generate **many scripts** (10+ per session)?
- Or curate **frameworks first**, then generate occasionally?

**Impact**: Determines if Framework Browser is Priority 2 or Priority 4

---

**Q2: Batch vs Single Generation?**
- Generate **one script at a time** (current API)?
- Or **batch variations** (3-5 scripts from one topic)?

**Impact**: Determines if batch generation is Phase 7 or Phase 8

---

**Q3: Script Editing Workflow?**
- Use generated scripts **as-is** (90% good enough)?
- Or **edit before use** (refine AI output)?

**Impact**: Determines if inline editing is Priority or Phase 8

---

**Q4: Export Format Preferences?**
- Plain text (.txt) sufficient?
- Need Markdown (.md) for formatting?
- Need PDF for presentation?

**Impact**: Determines which export formats to implement

---

**Q5: Mobile Access?**
- Will you use system on **desktop only**?
- Or need **mobile/tablet** access?

**Impact**: Determines if responsive design is Phase 7 or later

---

## Summary & Next Steps

### Current State
- ✅ **Backend Complete**: 33 endpoints, 7 models, 4 services
- ✅ **Phases 1-6 Complete**: Foundation, chunking, dedup, frameworks, generation
- ✅ **Tested Successfully**: Framework extraction, content generation working
- ❌ **Frontend**: Only 7 of 33 endpoints exposed (21% coverage)

### Critical Gap
**79% of backend functionality has no UI**
- Knowledge Bases: ZERO UI (14 endpoints)
- Frameworks: ZERO UI (3 endpoints)
- Content Generation: ZERO UI (3 endpoints) **← CORE FEATURE**

### Recommended Phase 7 Scope (7-9 hours)
**Priority 1**: Content Generation UI (4-5 hours)
**Priority 2**: KB Management (3-4 hours)
**Skip for Phase 8**: Framework Browser, Deduplication UI

### Phase 8+ Opportunities
- Framework Browser (2-3 hours)
- Batch generation (2 hours)
- Script editing (1-2 hours)
- Deduplication UI (2 hours)
- Export enhancements (1 hour)
- Analytics dashboard (3-4 hours)

### Success Metrics for Phase 7
- ✅ User can create Knowledge Base
- ✅ User can add videos to KB
- ✅ User can generate script from KB
- ✅ User can view generated scripts
- ✅ User can export scripts
- ✅ All metadata visible (cost, frameworks, tokens)

---

**Ready to implement Phase 7 after user confirmation on priorities.** 🚀
