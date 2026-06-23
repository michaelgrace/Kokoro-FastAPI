# Phase 7: What's Missing from Current Composer UI

**Date**: November 10, 2025  
**Current Status**: Backend complete (Phases 5-6), Frontend 30% complete  
**Goal**: Wire existing composer-sandbox UI to real backend APIs

---

## Executive Summary

Your **composer-sandbox UI is 95% complete**. You have:
- ✅ 3-column layout (Left sidebar, Main content, Right sidebar)
- ✅ Upload buttons (YouTube, PDFs, Audio/Video)
- ✅ KB list with stats display
- ✅ Generation form (textarea + button)
- ✅ Scripts list section
- ✅ Settings modal with framework toggles
- ✅ Producer-* design tokens and responsive patterns

**What's missing:**
1. Real API data (replace hardcoded values)
2. Content Library view (page view, not modal)
3. Script Detail view (page view, not modal)
4. Wire generation button to backend

**Estimated Time**: 8-10 hours total

---

## Missing Feature 1: Real API Data Integration

### Current State (Hardcoded)
```tsx
// composer-sandbox/src/app/composer/page.tsx
const kbs = [
  { id: '1', name: 'Quantum Physics', chunks: 127, frameworks: 23, scripts: 8 }
];

const scripts = [];  // Empty array

const frameworks = {
  whatIf: true,
  historical: false,
  // ... hardcoded toggles
};
```

### What's Needed

#### A. KB List (Left Sidebar)
**API**: `GET /knowledge-bases`  
**Replace**: Lines 111-152 in `page.tsx`

```tsx
// Fetch real KBs
const [kbs, setKbs] = useState([]);

useEffect(() => {
  fetch('http://localhost:58000/knowledge-bases')
    .then(res => res.json())
    .then(data => setKbs(data));
}, []);

// Display with real data:
{kbs.map(kb => (
  <div key={kb.id} onClick={() => setActiveKB(kb.id)}>
    <div className="text-13 font-bold">{kb.name}</div>
    <div className="text-11">{kb.video_count} videos • {kb.chunk_count} chunks</div>
    <div className="text-11">{kb.framework_count} frameworks • {kb.script_count} scripts</div>
  </div>
))}
```

**Time**: 30 minutes

---

#### B. Scripts List (Main Content)
**API**: `GET /knowledge-bases/{kb_id}/scripts`  
**Replace**: Lines 224-235 in `page.tsx`

```tsx
// Fetch real scripts for active KB
const [scripts, setScripts] = useState([]);

useEffect(() => {
  if (activeKB) {
    fetch(`http://localhost:58000/knowledge-bases/${activeKB}/scripts`)
      .then(res => res.json())
      .then(data => setScripts(data));
  }
}, [activeKB]);

// Display with real data:
{scripts.map(script => (
  <div key={script.id} onClick={() => viewScriptDetail(script)}>
    <h4>{script.title}</h4>
    <p>{script.hook.substring(0, 150)}...</p>
    <div>
      <span>📊 {script.word_count} words</span>
      <span>💰 ${script.generation_cost}</span>
      <span>🧠 {script.frameworks_used.length} frameworks</span>
    </div>
    <div>
      {script.frameworks_used.map(fw => (
        <span key={fw}>{fw}</span>
      ))}
    </div>
  </div>
))}
```

**Time**: 45 minutes

---

#### C. Frameworks in Settings Modal
**API**: `GET /knowledge-bases/{kb_id}/frameworks`  
**Replace**: Lines 20-26 in `SettingsModal.tsx`

```tsx
// Fetch real frameworks for active KB
const [frameworks, setFrameworks] = useState([]);

useEffect(() => {
  if (kbId) {
    fetch(`http://localhost:58000/knowledge-bases/${kbId}/frameworks`)
      .then(res => res.json())
      .then(data => setFrameworks(data));
  }
}, [kbId]);

// Display with real data:
{frameworks.map(fw => (
  <button key={fw.id} onClick={() => toggleFramework(fw.id)}>
    <span>{fw.name}</span>
    <div className="text-11">{fw.category}</div>
    <div className="text-11">Used {fw.usage_count}x</div>
  </button>
))}
```

**Time**: 45 minutes

---

#### D. Content Preview (Right Sidebar)
**API**: `GET /knowledge-bases/{kb_id}/videos`  
**Replace**: Lines 299-341 in `page.tsx`

```tsx
// Fetch real videos for active KB
const [videos, setVideos] = useState([]);

useEffect(() => {
  if (activeKB) {
    fetch(`http://localhost:58000/knowledge-bases/${activeKB}/videos?limit=3`)
      .then(res => res.json())
      .then(data => setVideos(data));
  }
}, [activeKB]);

// Display with real data:
{videos.map(video => (
  <div key={video.id}>
    <img src={`https://i.ytimg.com/vi/${video.video_id}/default.jpg`} />
    <div>{video.title || video.video_id}</div>
    <div>{video.duration} • {timeAgo(video.created_at)}</div>
  </div>
))}
```

**Time**: 30 minutes

---

## Missing Feature 2: Content Library View

### Current State
Right sidebar shows 2-3 videos with "View All →" button (does nothing)

### What's Needed
**New Component**: `ContentLibraryView.tsx`  
**Trigger**: Click "View All →" in Right Sidebar  
**API**: `GET /knowledge-bases/{kb_id}/videos`

### Implementation

```tsx
// Add to page.tsx state
const [currentView, setCurrentView] = useState<'scripts' | 'content-library' | 'script-detail'>('scripts');

// Main content switches based on view:
{currentView === 'scripts' && <ScriptsListView />}
{currentView === 'content-library' && <ContentLibraryView />}
{currentView === 'script-detail' && <ScriptDetailView />}
```

### ContentLibraryView.tsx Structure
```tsx
export function ContentLibraryView({ kbId, onBack }) {
  const [videos, setVideos] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [sortBy, setSortBy] = useState('date-desc');

  // Fetch all videos
  useEffect(() => {
    fetch(`http://localhost:58000/knowledge-bases/${kbId}/videos`)
      .then(res => res.json())
      .then(data => setVideos(data));
  }, [kbId]);

  // Filter and sort
  const filteredVideos = videos
    .filter(v => v.title?.toLowerCase().includes(searchTerm.toLowerCase()))
    .sort((a, b) => {
      if (sortBy === 'date-desc') return new Date(b.created_at) - new Date(a.created_at);
      if (sortBy === 'title-asc') return a.title.localeCompare(b.title);
      return 0;
    });

  return (
    <div>
      {/* Breadcrumb */}
      <div className="flex items-center gap-3 mb-6">
        <button onClick={onBack}>← Back</button>
        <h1>📚 Content Library</h1>
      </div>

      {/* Search & Filters */}
      <div className="mb-5">
        <input 
          type="text" 
          placeholder="Search..."
          value={searchTerm}
          onChange={e => setSearchTerm(e.target.value)}
        />
        <select value={sortBy} onChange={e => setSortBy(e.target.value)}>
          <option value="date-desc">Newest First</option>
          <option value="date-asc">Oldest First</option>
          <option value="title-asc">Title A-Z</option>
        </select>
      </div>

      {/* Table */}
      <table>
        <thead>
          <tr>
            <th>Content</th>
            <th>Duration</th>
            <th>Added</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {filteredVideos.map(video => (
            <tr key={video.id}>
              <td>
                <img src={`https://i.ytimg.com/vi/${video.video_id}/default.jpg`} />
                <div>
                  <div>{video.title || 'Untitled'}</div>
                  <div>{video.video_id}</div>
                </div>
              </td>
              <td>{video.duration}</td>
              <td>{formatDate(video.created_at)}</td>
              <td>
                <button>View Transcript</button>
                <button>Delete</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

**Features**:
- ✅ Breadcrumb navigation (Scripts > Content Library)
- ✅ Back button to return to scripts view
- ✅ Search by title or video ID
- ✅ Sort by date or title
- ✅ YouTube thumbnails
- ✅ Actual video titles (not just IDs)
- ✅ Duration display
- ✅ Delete action
- ❌ NO chunk count (not user-facing)
- ❌ NO "View Chunks" button (admin-only)

**Time**: 2-3 hours

---

## Missing Feature 3: Script Detail View

### Current State
Script cards in main content have "View Full Script →" button (does nothing)

### What's Needed
**New Component**: `ScriptDetailView.tsx`  
**Trigger**: Click script card or "View Full Script" button  
**API**: `GET /knowledge-bases/scripts/{script_id}`

### Implementation

```tsx
// Add to page.tsx
const [selectedScript, setSelectedScript] = useState(null);

function viewScriptDetail(scriptId) {
  fetch(`http://localhost:58000/knowledge-bases/scripts/${scriptId}`)
    .then(res => res.json())
    .then(script => {
      setSelectedScript(script);
      setCurrentView('script-detail');
    });
}
```

### ScriptDetailView.tsx Structure
```tsx
export function ScriptDetailView({ script, onBack }) {
  const [viewMode, setViewMode] = useState<'structured' | 'reading'>('structured');

  return (
    <div>
      {/* Breadcrumb */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <button onClick={onBack}>← Back</button>
          <div>
            <div className="text-11">Scripts / Script Detail</div>
            <h1 className="text-18 font-bold">{script.title}</h1>
          </div>
        </div>
        
        {/* View Toggle */}
        <div className="flex gap-1">
          <button 
            onClick={() => setViewMode('structured')}
            className={viewMode === 'structured' ? 'active' : ''}
          >
            📋 Structured
          </button>
          <button 
            onClick={() => setViewMode('reading')}
            className={viewMode === 'reading' ? 'active' : ''}
          >
            📖 Reading
          </button>
        </div>
      </div>

      {/* Structured View */}
      {viewMode === 'structured' && (
        <div className="space-y-6">
          {/* Quick Stats */}
          <div className="grid grid-cols-4 gap-3">
            <StatCard label="Words" value={script.word_count} />
            <StatCard label="Frameworks" value={script.frameworks_used.length} />
            <StatCard label="Cost" value={`$${script.generation_cost}`} />
            <StatCard label="Read Time" value={script.estimated_read_time} />
          </div>

          {/* Hook */}
          <Section 
            title="🎣 Hook" 
            framework={script.hook_framework}
            content={script.hook}
          />

          {/* Main Content */}
          <Section 
            title="📄 Main Content" 
            framework={script.main_framework}
            content={script.main_content}
          />

          {/* Conclusion */}
          <Section 
            title="🎯 Conclusion" 
            framework={script.conclusion_framework}
            content={script.conclusion}
          />

          {/* Export Buttons */}
          <div className="flex justify-end gap-3">
            <button onClick={() => exportTXT(script)}>📄 Export .txt</button>
            <button onClick={() => exportMD(script)}>📝 Export .md</button>
            <button onClick={() => copyToClipboard(script)}>📋 Copy</button>
          </div>
        </div>
      )}

      {/* Reading View */}
      {viewMode === 'reading' && (
        <div className="max-w-3xl mx-auto reading-mode">
          <h1>{script.title}</h1>
          <p>{script.hook}</p>
          <p>{script.main_content}</p>
          <p>{script.conclusion}</p>
          
          <div className="flex justify-center gap-3 mt-8">
            <button onClick={() => exportTXT(script)}>📄 Export .txt</button>
            <button onClick={() => exportMD(script)}>📝 Export .md</button>
            <button onClick={() => copyToClipboard(script)}>📋 Copy</button>
          </div>
        </div>
      )}
    </div>
  );
}
```

**Features**:
- ✅ Breadcrumb navigation (Scripts > Script Title)
- ✅ Back button to return to scripts view
- ✅ Toggle between Structured and Reading views
- ✅ Structured view shows Hook/Main/Conclusion with framework badges
- ✅ Reading view shows clean flowing text
- ✅ Quick stats (word count, frameworks, cost, read time)
- ✅ Export as .txt, .md, or copy to clipboard

**Time**: 2-3 hours

---

## Missing Feature 4: Upload Modal with Format Validation

### Current State
Upload buttons exist (YouTube, PDFs, Audio/Video) but open placeholder modals

### What's Needed
**New Component**: `UploadModal.tsx`  
**Supported Formats**: 
- **Video**: MP4, MOV, MKV, AVI, WebM
- **Audio**: MP3, WAV, M4A, AAC, OGG, FLAC
- **Documents**: PDF, TXT, DOCX, MD

### Implementation

```tsx
export function UploadModal({ type, onClose, onUpload }) {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);

  const acceptedFormats = {
    youtube: null,  // URL input, not file
    media: '.mp4,.mov,.mkv,.avi,.webm,.mp3,.wav,.m4a,.aac,.ogg,.flac',
    document: '.pdf,.txt,.docx,.md'
  };

  const maxSizes = {
    media: 500 * 1024 * 1024,  // 500 MB
    document: 50 * 1024 * 1024  // 50 MB
  };

  function validateFile(file) {
    // Check file size
    if (type === 'media' && file.size > maxSizes.media) {
      return 'File too large. Max size: 500 MB';
    }
    if (type === 'document' && file.size > maxSizes.document) {
      return 'File too large. Max size: 50 MB';
    }

    // Check file extension
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    const accepted = acceptedFormats[type].split(',');
    if (!accepted.includes(ext)) {
      return `Unsupported format. Accepted: ${acceptedFormats[type]}`;
    }

    return null;
  }

  async function handleUpload() {
    if (!file) return;

    const validationError = validateFile(file);
    if (validationError) {
      setError(validationError);
      return;
    }

    setUploading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('kb_id', activeKB);

      const endpoint = type === 'media' 
        ? '/files/upload/media' 
        : '/files/upload/document';

      const response = await fetch(`http://localhost:58000${endpoint}`, {
        method: 'POST',
        body: formData
      });

      if (!response.ok) throw new Error('Upload failed');

      const result = await response.json();
      onUpload(result);
      onClose();
      
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="modal">
      <h2>Upload {type === 'media' ? 'Audio/Video' : 'Document'}</h2>
      
      <div className="upload-info">
        <p>Supported formats:</p>
        <ul>
          {type === 'media' && (
            <>
              <li>Video: MP4, MOV, MKV, AVI, WebM</li>
              <li>Audio: MP3, WAV, M4A, AAC, OGG, FLAC</li>
              <li>Max size: 500 MB</li>
            </>
          )}
          {type === 'document' && (
            <>
              <li>Documents: PDF, TXT, DOCX, Markdown</li>
              <li>Max size: 50 MB</li>
            </>
          )}
        </ul>
      </div>

      <input 
        type="file" 
        accept={acceptedFormats[type]}
        onChange={e => setFile(e.target.files[0])}
      />

      {error && <div className="error">{error}</div>}

      <div className="actions">
        <button onClick={onClose} disabled={uploading}>
          Cancel
        </button>
        <button 
          onClick={handleUpload} 
          disabled={!file || uploading}
        >
          {uploading ? 'Uploading...' : 'Upload'}
        </button>
      </div>
    </div>
  );
}
```

**Time**: 1-2 hours

---

## Missing Feature 5: Wire Generation Button

### Current State
"Generate Content" button exists but does nothing

### What's Needed
**API**: `POST /knowledge-bases/{kb_id}/scripts/generate`  
**Wire**: Lines 215-222 in `page.tsx`

### Implementation

```tsx
const [isGenerating, setIsGenerating] = useState(false);
const [generateError, setGenerateError] = useState(null);

async function handleGenerate() {
  const prompt = document.querySelector('textarea').value;
  
  if (!prompt.trim()) {
    alert('Please enter a prompt');
    return;
  }

  setIsGenerating(true);
  setGenerateError(null);

  try {
    const response = await fetch(
      `http://localhost:58000/knowledge-bases/${activeKB}/scripts/generate`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: prompt,
          max_scripts: 1,
          target_word_count: 500,
          framework_selection: 'auto'  // or get from settings
        })
      }
    );

    if (!response.ok) throw new Error('Generation failed');

    const result = await response.json();
    
    // Add new script to list
    setScripts(prev => [result.script, ...prev]);
    
    // Clear textarea
    document.querySelector('textarea').value = '';
    
    // Show success message
    alert(`Script generated! Cost: $${result.script.generation_cost}`);
    
  } catch (error) {
    setGenerateError(error.message);
    alert('Generation failed: ' + error.message);
  } finally {
    setIsGenerating(false);
  }
}

// Update button:
<button 
  onClick={handleGenerate}
  disabled={isGenerating}
  className={isGenerating ? 'opacity-50 cursor-not-allowed' : ''}
>
  {isGenerating ? '⏳ Generating...' : '✨ Generate Content (Est. $0.0005)'}
</button>
```

**Features**:
- ✅ Loading state during generation
- ✅ Error handling
- ✅ Real-time cost estimate (update based on settings)
- ✅ Auto-add new script to list
- ✅ Clear textarea after success

**Time**: 1 hour

---

## Summary Checklist

### Phase 6b: Multi-Format Upload Backend (4-6 hours)
- [ ] **Media upload endpoint** - `POST /files/upload/media` (MP4, MOV, MP3, WAV, M4A)
- [ ] **Document upload endpoint** - `POST /files/upload/document` (PDF, TXT, DOCX)
- [ ] **Faster-Whisper integration** - Replace OpenAI Whisper with local faster-whisper
- [ ] **Docling integration** - Wire PDF text extraction
- [ ] **Update Video model** - Add `content_type` field (youtube | upload_video | upload_audio | upload_document)

### Phase 7a: Upload Modal with Validation (1-2 hours)
- [ ] **Create UploadModal.tsx** component with file validation
- [ ] **Add format restrictions** (video: 500MB, documents: 50MB)
- [ ] **Add supported formats list** in modal UI
- [ ] **Wire upload buttons** to open modal

### Phase 7b: Wire Real Data (2-3 hours)
- [ ] **KB List** - `GET /knowledge-bases` → Left Sidebar (30 min)
- [ ] **Scripts List** - `GET /knowledge-bases/{kb_id}/scripts` → Main Content (45 min)
- [ ] **Frameworks** - `GET /knowledge-bases/{kb_id}/frameworks` → Settings Modal (45 min)
- [ ] **Content Preview** - `GET /knowledge-bases/{kb_id}/videos?limit=3` → Right Sidebar (30 min)

### Phase 7c: Content Library View (2-3 hours)
- [ ] **Create ContentLibraryView.tsx** component (1 hour)
- [ ] **Add view switching** logic to `page.tsx` (30 min)
- [ ] **Wire "View All" button** in Right Sidebar (15 min)
- [ ] **Add search/filter/sort** functionality (45 min)
- [ ] **Add YouTube thumbnails** and real titles (30 min)

### Phase 7d: Script Detail View (2-3 hours)
- [ ] **Create ScriptDetailView.tsx** component (1 hour)
- [ ] **Add view switching** logic (reuse from 7c) (15 min)
- [ ] **Wire script card clicks** to show detail (15 min)
- [ ] **Implement Structured/Reading toggle** (30 min)
- [ ] **Add export functions** (.txt, .md, clipboard) (45 min)

### Phase 7e: Wire Generation Button (1 hour)
- [ ] **Add generation handler** with loading state (30 min)
- [ ] **Add error handling** and user feedback (15 min)
- [ ] **Auto-refresh scripts list** after generation (15 min)

---

## Testing Checklist

After implementation, verify:

### Navigation
- [ ] Click KB in left sidebar → updates main content and right sidebar
- [ ] Click "View All" in right sidebar → shows Content Library view
- [ ] Click "← Back" in Content Library → returns to Scripts view
- [ ] Click script card → shows Script Detail view
- [ ] Click "← Back" in Script Detail → returns to Scripts view
- [ ] Press `Esc` key → returns to Scripts view

### Data Display
- [ ] KB list shows real names, video counts, chunk counts
- [ ] Scripts list shows real titles, hooks, word counts, costs
- [ ] Frameworks in Settings Modal show real names and categories
- [ ] Content Library shows YouTube thumbnails and titles (not just IDs)
- [ ] Script Detail shows all sections (Hook, Main, Conclusion)

### Interactions
- [ ] Search in Content Library filters results
- [ ] Sort in Content Library changes order
- [ ] Toggle Structured/Reading view in Script Detail
- [ ] Export buttons download/copy correctly
- [ ] Generate button shows loading state
- [ ] Generate button adds new script to list
- [ ] Settings Modal updates framework selection

### Mobile Responsiveness
- [ ] All views work on mobile (test at 375px width)
- [ ] Breadcrumbs don't overflow
- [ ] Tables scroll horizontally if needed
- [ ] Buttons are finger-friendly (min 44px height)

---

## API Endpoints Reference

All endpoints use base URL: `http://localhost:58000`

### Knowledge Bases
- `GET /knowledge-bases` - List all KBs
- `GET /knowledge-bases/{kb_id}` - Get KB details
- `POST /knowledge-bases` - Create new KB

### Videos
- `GET /knowledge-bases/{kb_id}/videos` - List videos in KB
- `GET /videos/{video_id}` - Get video details
- `DELETE /videos/{video_id}` - Delete video

### Frameworks
- `GET /knowledge-bases/{kb_id}/frameworks` - List frameworks in KB
- `GET /frameworks/{framework_id}` - Get framework details

### Scripts
- `GET /knowledge-bases/{kb_id}/scripts` - List scripts in KB
- `GET /knowledge-bases/scripts/{script_id}` - Get script details
- `POST /knowledge-bases/{kb_id}/scripts/generate` - Generate new script
- `DELETE /knowledge-bases/scripts/{script_id}` - Delete script

### Jobs
- `GET /jobs` - List all jobs
- `GET /jobs/{job_id}` - Get job status

---

## Notes

### Design Decisions
- **No modals**: All views use page transitions (show/hide divs)
- **No chunk count**: Not user-facing, removed from UI
- **YouTube thumbnails**: Use `https://i.ytimg.com/vi/{video_id}/default.jpg`
- **Mobile-first**: All views work on mobile without overlays
- **Breadcrumb navigation**: Clear path back to Scripts view

### Future Enhancements (NOT in Phase 7)
- Pagination for large script lists
- Bulk delete in Content Library
- Script versioning/editing
- Framework usage analytics
- Cost tracking over time
- Export scripts in bulk
- Share script via link

---

**Ready to implement?** Start with Phase 7a (wire real data) since it's the foundation for everything else.

**Total Estimated Time**: 8-10 hours
