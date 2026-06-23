# UI Enhancement Plan - Composer to Downloader

**Date**: November 10, 2025  
**Status**: Mockup Phase  
**Goal**: Enhance existing composer-sandbox UI with backend features (KB management, frameworks, content library)

---

## ✅ **PROMISE: Stay True to Existing Design**

### **What We Already Have (composer-sandbox)**:

**Layout Structure** ✅:
```
├── Left Sidebar (240px)
│   ├── Mode Switcher (Studio/Composer/Curator)
│   ├── Create or Add to KB
│   │   ├── 📺 YouTube button
│   │   ├── 📄 PDFs button
│   │   └── 🎵 Audio/Video button
│   └── Knowledge Bases List
│       ├── Active KB (blue border)
│       └── Inactive KBs
│
├── Main Content (flexible)
│   ├── Header (Brand + Theme + Settings)
│   ├── Generation Form (textarea + generate button)
│   └── Generated Scripts List
│
└── Right Sidebar (360px)
    ├── Current Settings (format, frameworks, level, length)
    ├── Cost & Usage
    ├── Sources (Last Generation)
    └── Recent (This KB)
```

**Design Tokens** ✅:
- Colors: `producer-*` (bg-primary, bg-secondary, card, border, etc.)
- Typography: `text-11` to `text-24`, Inter font
- Spacing: `p-3` to `p-6`, consistent padding
- Components: Rounded cards, border states, hover effects

**Interactions** ✅:
- Collapsible sidebars (chevron buttons)
- Mobile responsive (drawer pattern)
- Theme toggle (light/dark)
- Settings modal (gear icon)

---

## 🎯 **What's Missing (Backend Features)**

### **1. Framework Browser** (Non-Negotiable)
**Where**: Settings modal already shows frameworks ✅
**Enhancement**: Make frameworks REAL (from API, not hardcoded)

**Current** (Settings Modal):
```tsx
// Hardcoded frameworks
const [frameworks, setFrameworks] = useState({
  whatIf: true,
  historical: false,
  metaphors: false,
  analogyLadder: true,
  openLoops: true,
  stories: false,
});
```

**Enhancement**:
```tsx
// Fetch from API: GET /knowledge-bases/{kb_id}/frameworks
const [frameworks, setFrameworks] = useState<Framework[]>([]);

// Display extracted frameworks:
// - Awakening Contrast Hook (Hook) - Used 12x
// - Cycle Completion Structure (Structure) - Used 8x
// - Living Codes Technique (Technique) - Used 7x
```

**UI Change**: **NONE** - just populate with real data!

---

### **2. Content Library** (Video/Audio/PDF Inventory)
**Where**: Right sidebar "Sources (Last Generation)" ✅
**Enhancement**: Make it browsable, not just "last generation"

**Current** (Right Sidebar):
```tsx
<div className="mb-6">
  <div className="text-13 font-bold uppercase tracking-wider mb-3">
    📚 Sources (Last Generation)
  </div>
  <div className="space-y-2">
    {/* Video 1 */}
    <div className="rounded-lg p-3 border border-producer-border bg-producer-card">
      <div className="text-12 font-semibold mb-1">Video 1</div>
      <div className="text-11 text-producer-text-secondary">
        3Blue1Brown • 2:34-4:12
      </div>
    </div>
  </div>
</div>
```

**Enhancement**:
```tsx
// Add button: "View All Content in This KB" → Opens modal

<ContentLibraryModal>
  - Search/filter content (YouTube, PDF, Audio)
  - Show metadata (title, duration/size, chunks, date)
  - Prevent duplicate detection
  - Export CSV for records
</ContentLibraryModal>
```

**UI Change**: **Minimal** - add "View All" button, create modal

---

### **3. KB Statistics** (What's in my KB?)
**Where**: Left sidebar KB list ✅
**Enhancement**: Show real stats from API

**Current** (Left Sidebar):
```tsx
<div className="p-3 rounded-lg mb-2 cursor-pointer border-2 border-blue-500 bg-blue-500/10">
  <div className="flex items-center gap-2 mb-1.5">
    <div className="text-13 font-bold flex-1">
      🧠 Quantum Physics
    </div>
    <div className="text-11 font-semibold px-2 py-0.5 rounded bg-producer-bg-tertiary">
      127  {/* What is this number? */}
    </div>
  </div>
  <div className="text-11 flex items-center gap-1.5">
    <span className="w-1.5 h-1.5 rounded-full bg-green-500"></span>
    <span>23 frameworks • 8 scripts</span>
  </div>
</div>
```

**Enhancement**:
```tsx
// Fetch from API: GET /knowledge-bases/{kb_id}/stats
<div className="text-11 flex items-center gap-1.5">
  <span>15 items • 67 chunks • 12 frameworks • 5 scripts</span>
</div>
```

**UI Change**: **NONE** - just show real stats!

---

### **4. Generated Scripts Grid** (Show Generated Content)
**Where**: Main content "Generated Scripts" section ✅
**Enhancement**: Populate with real data

**Current** (Main Content):
```tsx
<div className="rounded-xl p-5 border border-producer-border bg-producer-card">
  <div className="flex items-center justify-between mb-4">
    <div className="text-14 font-bold">📝 Generated Scripts</div>
    <div className="text-13 text-producer-text-muted">Showing 1-5 of 8</div>
  </div>
  
  <div className="text-13 text-center py-8 text-producer-text-muted">
    No scripts generated yet. Create your first script above! 🚀
  </div>
</div>
```

**Enhancement**:
```tsx
// Fetch from API: GET /knowledge-bases/{kb_id}/scripts

{scripts.map(script => (
  <div key={script.id} className="p-4 border rounded-lg cursor-pointer hover:border-blue-500">
    <h4>{script.title}</h4>
    <p className="text-11">{script.word_count} words • ${script.cost} • {timeAgo}</p>
    <button onClick={() => viewScript(script.id)}>View Full Script</button>
  </div>
))}

// Click → Open modal with full script (hook, content, conclusion, frameworks)
```

**UI Change**: **Minimal** - cards instead of empty state, add modal

---

### **5. Upload Progress** (File Upload Status)
**Where**: Left sidebar "Create or Add to KB" buttons ✅
**Enhancement**: Show upload progress when files are processing

**Current** (Left Sidebar):
```tsx
<button onClick={() => setKbModalOpen(true)} className="w-full flex items-center gap-3 p-3 mb-2 rounded-lg border-2 border-blue-500 bg-blue-500/10">
  <div className="w-8 h-8 flex items-center justify-center bg-blue-500/20 rounded text-lg">
    📺
  </div>
  <span className="text-13 font-semibold">YouTube</span>
</button>
```

**Enhancement**:
```tsx
// When upload is processing, show progress in Right Sidebar "Recent (This KB)" section

<div className="rounded-lg p-3 border border-orange-500 bg-orange-500/10">
  <div className="text-12 font-semibold mb-1">Uploading: podcast.mp3</div>
  <div className="text-11 text-producer-text-secondary">Transcribing... 34%</div>
  <div className="w-full bg-producer-bg-tertiary rounded-full h-1.5 mt-2">
    <div className="bg-orange-500 h-1.5 rounded-full" style={{width: '34%'}}></div>
  </div>
</div>
```

**UI Change**: **Minimal** - reuse existing "Recent" section for progress

---

## 📋 **What We'll Create: 3 HTML Mockups**

### **Mockup A: Current State Enhanced** (Base Reference)
**Purpose**: Your existing UI with real API data populated

**Changes from Current**:
- KB list: Real stats from API
- Frameworks in settings: Real extracted frameworks
- Scripts section: Real generated scripts (if any)
- Sources: Real content items from KB

**File**: `mockup-a-current-enhanced.html`

---

### **Mockup B: Content Library Modal** (New Feature)
**Purpose**: Show "View All Content" modal when user clicks "View All" in Right Sidebar

**Addition**:
- Modal overlay (same pattern as SettingsModal)
- Searchable table of all content (YouTube, PDF, Audio)
- Filter by type (icons: 📺 📄 🎵)
- Show metadata: Title, Type, Duration/Size, Chunks, Date Added
- Export CSV button

**File**: `mockup-b-content-library.html`

---

### **Mockup C: Script Viewer Modal** (New Feature)
**Purpose**: Show full script when user clicks "View" on generated script

**Addition**:
- Modal overlay (same pattern as SettingsModal)
- Full script display:
  - Title
  - Hook section
  - Main content section
  - Conclusion section
  - Key points list
  - Frameworks used (badges)
  - Metadata (word count, cost, tokens, date)
- Export buttons (.txt, .md, copy to clipboard)

**File**: `mockup-c-script-viewer.html`

---

## 🎯 **Implementation Strategy**

### **Phase 1: HTML Mockups** (2-3 hours)
Create 3 interactive HTML files with:
- Your existing color scheme (`producer-*` tokens)
- Your existing component styles
- Real data from your test results
- Working interactions (tabs, modals, filters)

### **Phase 2: Cherry-Pick & Refine** (1 hour)
- You review all 3 mockups
- Identify what works / what doesn't
- Mix and match features
- Request adjustments

### **Phase 3: Transfer to Next.js** (6-8 hours)
- Convert approved mockup HTML → Next.js components
- Wire up API endpoints
- Add state management
- Test with real backend

---

## 🔧 **Technical Notes**

### **Files We'll Touch** (Next.js Implementation):
```
packages/composer-sandbox/src/app/composer/
├── page.tsx                           (Main page - enhance scripts section)
├── components/
│   ├── SettingsModal.tsx             (Enhance frameworks with API data)
│   ├── ContentLibraryModal.tsx       (NEW - content inventory)
│   ├── ScriptViewerModal.tsx         (NEW - full script display)
│   └── KBBuildModal.tsx              (Enhance with upload progress)
```

### **API Endpoints We'll Use**:
```
GET /knowledge-bases                   (List KBs for left sidebar)
GET /knowledge-bases/{kb_id}/stats     (KB statistics)
GET /knowledge-bases/{kb_id}/videos    (Content list for library modal)
GET /knowledge-bases/{kb_id}/frameworks (Frameworks for settings modal)
GET /knowledge-bases/{kb_id}/scripts   (Scripts list for main content)
GET /knowledge-bases/scripts/{script_id} (Full script for viewer modal)
POST /knowledge-bases/{kb_id}/generate  (Generate content)
POST /files/upload/media               (Upload audio/video - Phase 6b)
POST /files/upload/document            (Upload PDF/TXT - Phase 6b)
```

### **State Management** (if needed):
```tsx
// Option A: React Context (simple, already using for theme)
<KBContext.Provider value={{ activeKB, frameworks, scripts }}>

// Option B: Zustand (lightweight state management)
const useKBStore = create((set) => ({
  activeKB: null,
  frameworks: [],
  scripts: [],
  ...
}));
```

---

## ✅ **Design Principles We're Following**

1. **No Layout Changes** - Same 3-column structure
2. **No Color Changes** - Same producer-* palette
3. **No Pattern Changes** - Same modals, cards, buttons
4. **Only Additions**:
   - Content Library Modal (new)
   - Script Viewer Modal (new)
   - Real API data (replaces hardcoded)
   - Upload progress indicators (reuse existing space)

---

## 📊 **Before vs After**

### **Before** (Current composer-sandbox):
- ✅ Beautiful UI layout
- ❌ Hardcoded frameworks
- ❌ Empty scripts section
- ❌ No content inventory
- ❌ No script viewing
- ❌ No upload progress

### **After** (Enhanced):
- ✅ Same beautiful UI layout
- ✅ Real extracted frameworks (from GPT-4)
- ✅ Real generated scripts (from GPT-4 + RAGFlow)
- ✅ Content library modal (inventory management)
- ✅ Script viewer modal (full content display)
- ✅ Upload progress (in existing "Recent" section)

---

## 🚀 **Next Steps**

1. **Create 3 HTML mockups** (2-3 hours) - **STARTING NOW**
2. **Review together** - You cherry-pick features
3. **Refine mockups** - Iterate until perfect
4. **Transfer to Next.js** - Convert approved design
5. **Wire backend** - Connect API endpoints
6. **Test end-to-end** - Generate real content!

---

**Let's create those mockups!** 🎨
