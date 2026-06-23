# Tomorrow's Session Plan: Complete Composer UI + Backend Integration

**Date**: November 11, 2025  
**Session Goal**: Complete multi-format upload support, then wire entire Composer UI to backend  
**Estimated Time**: 10-14 hours (full day)

---

## Current Status (End of November 10, 2025)

### ✅ COMPLETE
- [x] Phase 5: Framework Extraction (GPT-4o-mini, $0.000828/video)
- [x] Phase 6: Content Generation (GPT-4o-mini, $0.000482/script)
- [x] Backend APIs: 33 endpoints (KBs, videos, frameworks, scripts, jobs)
- [x] Database models: 7 tables (KnowledgeBase, KBVideo, Video, TranscriptChunk, Framework, GeneratedScript, Job)
- [x] UI Design: Complete (3 views, all components, producer-* design tokens)
- [x] Mockups: Final consolidated mockup with page transitions (not modals)
- [x] Documentation: PHASE-7-MISSING-FEATURES.md with complete checklist

### 🔧 IN PROGRESS
- [ ] Phase 6b: Multi-format upload backend (YouTube ✅, Audio/Video/PDF ❌)
- [ ] Phase 7: Wire UI to backend (0% complete)

---

## Tomorrow's Workflow

### **Session Start (~9:00 AM)**
1. **Review mockup** - Open `mockup-final-consolidated.html` in browser
2. **Review plan** - Read `PHASE-7-MISSING-FEATURES.md`
3. **Start Docker** - `docker compose up -d` (api-downloader, postgres, ragflow)
4. **Test current backend** - Verify Phase 5-6 endpoints still work

---

## Phase 6b: Multi-Format Upload Backend (4-6 hours)

**Goal**: Support audio files (MP3, WAV, M4A), video files (MP4, MOV), and documents (PDF, TXT, DOCX)

### Task 1: Media Upload Endpoint (2 hours)
**File**: `packages/downloader/api/routes/files.py` (NEW)

**Acceptance Criteria**:
- [ ] `POST /files/upload/media` accepts MP4, MOV, MKV, MP3, WAV, M4A
- [ ] Validates file size (max 500 MB)
- [ ] Validates file extension
- [ ] Saves to persistent storage (e.g., `/app/uploads/media/`)
- [ ] Returns file metadata: `{ file_id, filename, size, duration, content_type }`

**Test**:
```powershell
# Upload MP3 file
$file = Get-Item "C:\test-audio.mp3"
$form = @{
    file = $file
    kb_id = "your-kb-id"
}
Invoke-RestMethod -Uri "http://localhost:58000/files/upload/media" -Method Post -Form $form
```

---

### Task 2: Document Upload Endpoint (1 hour)
**File**: `packages/downloader/api/routes/files.py`

**Acceptance Criteria**:
- [ ] `POST /files/upload/document` accepts PDF, TXT, DOCX, MD
- [ ] Validates file size (max 50 MB)
- [ ] Validates file extension
- [ ] Saves to persistent storage (e.g., `/app/uploads/documents/`)
- [ ] Returns file metadata: `{ file_id, filename, size, page_count, content_type }`

**Test**:
```powershell
# Upload PDF file
$file = Get-Item "C:\test-document.pdf"
$form = @{
    file = $file
    kb_id = "your-kb-id"
}
Invoke-RestMethod -Uri "http://localhost:58000/files/upload/document" -Method Post -Form $form
```

---

### Task 3: Faster-Whisper Integration (2-3 hours)
**File**: `packages/downloader/api/services/transcription.py` (NEW)

**Why Faster-Whisper?**
- 4x faster than OpenAI Whisper
- Runs locally (no API costs)
- Same accuracy
- Better for batch processing

**Acceptance Criteria**:
- [ ] Install `faster-whisper` library
- [ ] Create `transcribe_audio()` function
- [ ] Support MP3, WAV, M4A, MP4 (extract audio)
- [ ] Return transcript with timestamps
- [ ] Handle long files (>1 hour)
- [ ] Add to job queue (async processing)

**Implementation Sketch**:
```python
from faster_whisper import WhisperModel

def transcribe_audio(file_path: str, job_id: str):
    """Transcribe audio file using Faster-Whisper"""
    model = WhisperModel("base", device="cpu")  # or "cuda" if GPU available
    
    segments, info = model.transcribe(file_path, beam_size=5)
    
    transcript = []
    for segment in segments:
        transcript.append({
            'start': segment.start,
            'end': segment.end,
            'text': segment.text
        })
    
    return {
        'transcript': transcript,
        'language': info.language,
        'duration': info.duration
    }
```

**Test**:
```python
# Test transcription
result = transcribe_audio('/app/uploads/media/test-audio.mp3', 'test-job-123')
print(f"Duration: {result['duration']}s")
print(f"Language: {result['language']}")
print(f"Segments: {len(result['transcript'])}")
```

---

### Task 4: Docling PDF Integration (1 hour)
**File**: `packages/downloader/api/services/document_processing.py` (NEW)

**Acceptance Criteria**:
- [ ] Call Docling API to extract text from PDF
- [ ] Return structured text with page numbers
- [ ] Handle multi-page PDFs
- [ ] Add to job queue (async processing)

**Implementation Sketch**:
```python
import requests

def extract_pdf_text(file_path: str, job_id: str):
    """Extract text from PDF using Docling"""
    # Docling is already running in docker-compose
    with open(file_path, 'rb') as f:
        response = requests.post(
            'http://docling:5000/extract',
            files={'file': f}
        )
    
    if response.ok:
        result = response.json()
        return {
            'text': result['text'],
            'pages': result['page_count'],
            'metadata': result.get('metadata', {})
        }
    else:
        raise Exception(f"Docling extraction failed: {response.text}")
```

**Test**:
```python
# Test PDF extraction
result = extract_pdf_text('/app/uploads/documents/test.pdf', 'test-job-456')
print(f"Pages: {result['pages']}")
print(f"Text length: {len(result['text'])} chars")
```

---

### Task 5: Update Video Model (30 min)
**File**: `packages/downloader/api/models/video.py`

**Changes**:
```python
class Video(Base):
    __tablename__ = 'videos'
    
    id = Column(String, primary_key=True)
    video_id = Column(String, nullable=False)  # YouTube ID or filename
    title = Column(String)
    duration = Column(Integer)  # seconds
    
    # NEW FIELD
    content_type = Column(
        Enum('youtube', 'upload_video', 'upload_audio', 'upload_document', name='content_type_enum'),
        nullable=False,
        default='youtube'
    )
    
    # NEW FIELD (for uploaded files)
    file_path = Column(String)  # e.g., "/app/uploads/media/audio-123.mp3"
    
    transcript = Column(Text)
    created_at = Column(DateTime, default=func.now())
```

**Migration**:
```bash
# Run inside api-downloader container
docker exec -it api-downloader bash
alembic revision --autogenerate -m "Add content_type and file_path to videos"
alembic upgrade head
```

---

## Phase 7: Wire UI to Backend (6-8 hours)

**Goal**: Connect composer-sandbox UI to all backend APIs

### Task 1: Upload Modal with Validation (1-2 hours)
**File**: `packages/composer-sandbox/src/app/composer/components/UploadModal.tsx` (NEW)

**Acceptance Criteria**:
- [ ] Modal opens when clicking upload buttons
- [ ] Shows supported formats for each type (YouTube/Media/Document)
- [ ] Validates file size before upload
- [ ] Validates file extension
- [ ] Shows upload progress bar
- [ ] Shows error messages
- [ ] Closes and refreshes content list on success

**Test**:
- [ ] Click "📺 YouTube" → shows URL input
- [ ] Click "🎵 Audio/Video" → shows file picker (MP4, MP3, WAV, M4A only)
- [ ] Click "📄 PDFs" → shows file picker (PDF, TXT, DOCX only)
- [ ] Try uploading 600 MB video → shows error "File too large"
- [ ] Try uploading .exe file → shows error "Unsupported format"
- [ ] Upload valid MP3 → shows progress → closes modal → adds to content list

---

### Task 2: Wire KB List (30 min)
**File**: `packages/composer-sandbox/src/app/composer/page.tsx`

**Changes**:
```tsx
// Replace hardcoded KB list
const [kbs, setKbs] = useState([]);

useEffect(() => {
  fetch('http://localhost:58000/knowledge-bases')
    .then(res => res.json())
    .then(data => setKbs(data))
    .catch(err => console.error('Failed to load KBs:', err));
}, []);
```

**Test**:
- [ ] Left sidebar shows real KB names
- [ ] Shows real video/chunk counts
- [ ] Shows real framework/script counts
- [ ] Click KB → updates active KB

---

### Task 3: Wire Scripts List (45 min)
**File**: `packages/composer-sandbox/src/app/composer/page.tsx`

**Changes**:
```tsx
// Replace hardcoded scripts
const [scripts, setScripts] = useState([]);

useEffect(() => {
  if (activeKB) {
    fetch(`http://localhost:58000/knowledge-bases/${activeKB}/scripts`)
      .then(res => res.json())
      .then(data => setScripts(data))
      .catch(err => console.error('Failed to load scripts:', err));
  }
}, [activeKB]);
```

**Test**:
- [ ] Main content shows real script titles
- [ ] Shows real hooks (first 150 chars)
- [ ] Shows real word counts, costs, framework counts
- [ ] Shows real framework names as badges
- [ ] Click script → opens Script Detail view

---

### Task 4: Wire Frameworks in Settings Modal (45 min)
**File**: `packages/composer-sandbox/src/app/composer/components/SettingsModal.tsx`

**Changes**:
```tsx
// Replace hardcoded frameworks
const [frameworks, setFrameworks] = useState([]);

useEffect(() => {
  if (kbId) {
    fetch(`http://localhost:58000/knowledge-bases/${kbId}/frameworks`)
      .then(res => res.json())
      .then(data => setFrameworks(data))
      .catch(err => console.error('Failed to load frameworks:', err));
  }
}, [kbId]);
```

**Test**:
- [ ] Settings modal shows real framework names
- [ ] Shows real categories (Hook, Structure, Technique)
- [ ] Shows real usage counts
- [ ] Toggle framework selection → updates state

---

### Task 5: Wire Content Preview (30 min)
**File**: `packages/composer-sandbox/src/app/composer/page.tsx`

**Changes**:
```tsx
// Replace hardcoded content preview
const [videos, setVideos] = useState([]);

useEffect(() => {
  if (activeKB) {
    fetch(`http://localhost:58000/knowledge-bases/${activeKB}/videos?limit=3`)
      .then(res => res.json())
      .then(data => setVideos(data))
      .catch(err => console.error('Failed to load videos:', err));
  }
}, [activeKB]);
```

**Test**:
- [ ] Right sidebar shows 2-3 real videos
- [ ] Shows YouTube thumbnails
- [ ] Shows real titles (not just video IDs)
- [ ] Shows real durations
- [ ] Shows time added (e.g., "2 days ago")

---

### Task 6: Create Content Library View (2-3 hours)
**File**: `packages/composer-sandbox/src/app/composer/views/ContentLibraryView.tsx` (NEW)

**Acceptance Criteria**:
- [ ] Shows all content in KB (videos, PDFs, audio)
- [ ] Search by title or video ID
- [ ] Filter by type (YouTube, PDF, Audio, Video)
- [ ] Sort by date or title
- [ ] Shows YouTube thumbnails
- [ ] Shows real titles and durations
- [ ] Delete button removes content
- [ ] Back button returns to Scripts view

**Test**:
- [ ] Click "View All →" in right sidebar → shows Content Library
- [ ] Search "awakening" → filters to matching items
- [ ] Filter "YouTube" → shows only YouTube videos
- [ ] Sort "Oldest First" → reorders list
- [ ] Click "← Back" → returns to Scripts view

---

### Task 7: Create Script Detail View (2-3 hours)
**File**: `packages/composer-sandbox/src/app/composer/views/ScriptDetailView.tsx` (NEW)

**Acceptance Criteria**:
- [ ] Shows full script (Hook, Main Content, Conclusion)
- [ ] Shows framework badges for each section
- [ ] Toggle between Structured and Reading views
- [ ] Export as .txt, .md, or copy to clipboard
- [ ] Shows metadata (word count, cost, tokens, date)
- [ ] Back button returns to Scripts view

**Test**:
- [ ] Click script card → shows Script Detail
- [ ] Toggle "📖 Reading" → shows clean flowing text
- [ ] Toggle "📋 Structured" → shows sections with framework badges
- [ ] Click "Export .txt" → downloads text file
- [ ] Click "Copy to Clipboard" → copies full script
- [ ] Click "← Back" → returns to Scripts view

---

### Task 8: Wire Generation Button (1 hour)
**File**: `packages/composer-sandbox/src/app/composer/page.tsx`

**Changes**:
```tsx
const [isGenerating, setIsGenerating] = useState(false);

async function handleGenerate() {
  const prompt = document.querySelector('textarea').value;
  if (!prompt.trim()) return alert('Please enter a prompt');

  setIsGenerating(true);

  try {
    const response = await fetch(
      `http://localhost:58000/knowledge-bases/${activeKB}/scripts/generate`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt,
          max_scripts: 1,
          target_word_count: 500,
          framework_selection: 'auto'
        })
      }
    );

    if (!response.ok) throw new Error('Generation failed');

    const result = await response.json();
    setScripts(prev => [result.script, ...prev]);
    document.querySelector('textarea').value = '';
    alert(`Script generated! Cost: $${result.script.generation_cost}`);

  } catch (err) {
    alert('Generation failed: ' + err.message);
  } finally {
    setIsGenerating(false);
  }
}
```

**Test**:
- [ ] Enter prompt → click "✨ Generate Content"
- [ ] Button shows "⏳ Generating..." during generation
- [ ] After 3-5 seconds → new script appears in list
- [ ] Textarea clears after success
- [ ] Alert shows generation cost

---

## End-to-End Testing (1-2 hours)

### Test Flow 1: YouTube Video → Script Generation
1. [ ] Create new KB "Test KB"
2. [ ] Upload YouTube video (paste URL)
3. [ ] Wait for chunking job to complete
4. [ ] Wait for framework extraction job to complete
5. [ ] Enter prompt: "Explain this topic to beginners"
6. [ ] Click "Generate Content"
7. [ ] Wait for script generation (3-5 seconds)
8. [ ] Verify new script appears in list
9. [ ] Click script → verify Hook/Main/Conclusion
10. [ ] Verify framework badges match extraction
11. [ ] Export as .txt → verify downloaded file

### Test Flow 2: Audio Upload → Script Generation
1. [ ] Click "🎵 Audio/Video" button
2. [ ] Upload MP3 file (< 500 MB)
3. [ ] Wait for transcription job (faster-whisper)
4. [ ] Wait for chunking job
5. [ ] Wait for framework extraction job
6. [ ] Generate script using same prompt
7. [ ] Verify script uses audio content

### Test Flow 3: PDF Upload → Script Generation
1. [ ] Click "📄 PDFs" button
2. [ ] Upload PDF file (< 50 MB)
3. [ ] Wait for Docling extraction job
4. [ ] Wait for chunking job
5. [ ] Wait for framework extraction job
6. [ ] Generate script using PDF content
7. [ ] Verify script references document

### Test Flow 4: Content Library Management
1. [ ] Click "View All →" in right sidebar
2. [ ] Verify all 3 content items appear (YouTube, MP3, PDF)
3. [ ] Verify thumbnails show for YouTube
4. [ ] Verify durations show correctly
5. [ ] Search "test" → verify filtering works
6. [ ] Sort "Oldest First" → verify order changes
7. [ ] Click "Delete" on one item → verify removal
8. [ ] Click "← Back" → return to Scripts view

---

## Session End Checklist

Before ending tomorrow's session, verify:

### Functionality
- [ ] All 33 backend endpoints working
- [ ] All 3 upload types working (YouTube, Audio/Video, PDF)
- [ ] All 3 processing jobs working (transcription, chunking, framework extraction)
- [ ] Script generation working with all content types
- [ ] All 3 UI views working (Scripts List, Content Library, Script Detail)
- [ ] All navigation working (breadcrumbs, back buttons, view switching)

### Data Validation
- [ ] KB list shows real data
- [ ] Scripts list shows real data
- [ ] Frameworks show real data
- [ ] Content Library shows real data with thumbnails
- [ ] Script Detail shows all sections correctly

### User Experience
- [ ] Upload modal validation prevents bad files
- [ ] Generation button shows loading state
- [ ] Error messages show when things fail
- [ ] Export buttons download correct files
- [ ] Mobile responsive (test at 375px width)

### Documentation
- [ ] Update TODO list with Phase 7 completion
- [ ] Create SESSION-SUMMARY-20251111.md
- [ ] Update PROJECT-CONTEXT.md with new features
- [ ] Take screenshots of working UI

---

## If We Have Extra Time

### Polish Tasks (Optional)
- [ ] Add pagination to scripts list (show 10 per page)
- [ ] Add "Delete KB" button with confirmation
- [ ] Add "Duplicate Script" feature
- [ ] Add cost tracking graph in right sidebar
- [ ] Add framework usage analytics
- [ ] Add "Recently Used Prompts" dropdown
- [ ] Add keyboard shortcuts (Esc to go back, Ctrl+Enter to generate)

---

## Notes for Tomorrow

### What's Working Today
- ✅ YouTube download + chunking
- ✅ Framework extraction (GPT-4o-mini)
- ✅ Script generation (RAGFlow + GPT-4o-mini)
- ✅ All backend APIs tested and documented
- ✅ UI design complete with mockups

### What We're Adding Tomorrow
- 🔧 Audio file upload + faster-whisper transcription
- 🔧 Video file upload + audio extraction + transcription
- 🔧 PDF upload + Docling text extraction
- 🔧 Wire all UI to backend APIs
- 🔧 End-to-end testing with all content types

### Success Criteria
By end of tomorrow, we should be able to:
1. Upload YouTube video, audio file, or PDF
2. Wait for automatic processing (transcription, chunking, framework extraction)
3. Enter prompt and generate script
4. View full script with frameworks applied
5. Export script as .txt or .md
6. Search and manage all content in KB

**Total Estimated Time**: 10-14 hours (full day of focused work)

---

**Ready to ship!** 🚀
