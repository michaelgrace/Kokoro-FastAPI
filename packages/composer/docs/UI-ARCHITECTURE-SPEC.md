# UI Architecture Specification

**Project**: YouTube Knowledge Base Content Generator  
**Date**: November 10, 2025  
**Status**: Design Complete, Ready for Implementation

---

## Design Principles

### 1. **Information Hierarchy**
- **Primary actions** at the top level (Generate Content, Create KB)
- **Secondary actions** in context (Add Video, Extract Frameworks)
- **Settings/stats** collapsed by default (minimize clutter)

### 2. **Navigation Pattern**
- **Sidebar** for main sections (Jobs, KBs, Videos, AI Studio)
- **Tabs** for related content within a page (KB Videos/Frameworks/Scripts)
- **Modals** for full-screen content (Script viewer, Framework detail)
- **Slide-ins** for quick forms (Add video to KB, Edit KB)

### 3. **Data Density**
- **Cards** for browsable collections (KB grid, Script grid)
- **Tables** for detailed lists (Video list, Job queue)
- **Compact lists** for nested data (Frameworks on KB detail)

### 4. **Responsive Strategy**
- **Desktop-first** (primary use case)
- **Mobile-friendly** (future enhancement, not Phase 7 MVP)

---

## Layout Structure

### Base Layout (All Pages)

```
┌─────────────────────────────────────────────────────────────┐
│  [Logo] Knowledge Base Studio                    [User ▾]   │ Header (60px)
├──────────┬──────────────────────────────────────────────────┤
│          │                                                   │
│  Sidebar │  Main Content Area                               │
│  (240px) │  (Flexible width)                                │
│          │                                                   │
│  📥 Jobs │  • Dashboard cards                               │
│  📚 KBs  │  • Data tables                                   │
│  🎬 Videos│  • Forms                                        │
│  🧠 AI   │  • Modals (overlay)                              │
│          │  • Slide-ins (right side)                        │
│  ─────── │                                                   │
│  ⚙️ Stats│                                                  │
│  (Colaps)│                                                   │
│          │                                                   │
└──────────┴──────────────────────────────────────────────────┘
```

**Sidebar Navigation**:
- Fixed position
- 240px width
- 4 main links + 1 collapsible section
- Active state highlighting

**Main Content Area**:
- Flexible width (100% - 240px)
- Padding: 24px
- Max-width: 1400px (center on large screens)

---

## Page 1: 📥 Jobs (Keep Existing Design)

**Status**: Already implemented, keep as-is ✅

**What Exists**:
- Job creation form (URL, type, enrichment checkbox)
- Job list table with live polling
- Status badges (QUEUED, RUNNING, SUCCESS, ERROR)
- Cancel button for running jobs
- Real-time progress updates

**No Changes Needed**: This workflow is solid.

---

## Page 2: 📚 Knowledge Bases (NEW)

### Default View: KB Grid

```
┌─────────────────────────────────────────────────────────────┐
│  📚 Knowledge Bases                            [+ Create KB] │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────┐  │
│  │ 🧠 Quantum       │  │ ⚡ Spiritual     │  │ 🎯 Tech  │  │
│  │ Physics          │  │ Awakening        │  │ Reviews  │  │
│  │                  │  │                  │  │          │  │
│  │ 15 videos        │  │ 8 videos         │  │ 3 videos │  │
│  │ 67 chunks        │  │ 34 chunks        │  │ 12 chunks│  │
│  │ 12 frameworks    │  │ 5 frameworks     │  │ 2 framew.│  │
│  │ 5 scripts        │  │ 2 scripts        │  │ 0 scripts│  │
│  │                  │  │                  │  │          │  │
│  │ Last: 2 days ago │  │ Last: 5 hrs ago  │  │ Last: 1w │  │
│  │                  │  │                  │  │          │  │
│  │ [Open →]         │  │ [Open →]         │  │ [Open →] │  │
│  └──────────────────┘  └──────────────────┘  └──────────┘  │
│                                                              │
│  (Empty state if no KBs)                                    │
│  ┌────────────────────────────────────────────────────────┐ │
│  │                                                         │ │
│  │  📚 No Knowledge Bases Yet                             │ │
│  │                                                         │ │
│  │  Create your first knowledge base to start             │ │
│  │  organizing videos and generating content.             │ │
│  │                                                         │ │
│  │            [+ Create Your First KB]                    │ │
│  │                                                         │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

**Components**:
- **KB Card** (280px x 320px):
  - Emoji icon (user-selected or auto-assigned)
  - KB name (truncated at 30 chars)
  - 4 stat rows (videos, chunks, frameworks, scripts)
  - Last updated timestamp
  - "Open →" button (hover effect)

**Click [+ Create KB]** → Modal:
```
┌────────────────────────────────────────────┐
│  Create Knowledge Base                 [×] │
├────────────────────────────────────────────┤
│                                            │
│  Name *                                    │
│  ┌────────────────────────────────────┐   │
│  │ Quantum Physics                     │   │
│  └────────────────────────────────────┘   │
│                                            │
│  Description (optional)                    │
│  ┌────────────────────────────────────┐   │
│  │ Videos about quantum mechanics,     │   │
│  │ entanglement, and field theory      │   │
│  │                                     │   │
│  └────────────────────────────────────┘   │
│                                            │
│  Icon                                      │
│  🧠 🎯 ⚡ 📚 🎬 🔬 🌌 💡 🚀 ✨           │
│  (Click to select)                         │
│                                            │
│  RAGFlow Dataset (optional)                │
│  ┌────────────────────────────────────┐   │
│  │ Auto-create                      ▾ │   │
│  └────────────────────────────────────┘   │
│                                            │
│            [Cancel]  [Create KB]           │
└────────────────────────────────────────────┘
```

---

### KB Detail View

**Click [Open →] on KB Card**:

```
┌─────────────────────────────────────────────────────────────┐
│  ← Back to KBs    🧠 Quantum Physics         [Edit] [Delete]│
├─────────────────────────────────────────────────────────────┤
│  Understanding quantum mechanics, entanglement, field theory │
│  Created: Oct 15, 2025 | RAGFlow: ✓ Connected              │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─ Quick Actions ──────────────────────────────────────┐   │
│  │                                                       │   │
│  │  [✨ Generate Content]  [🧠 Extract Frameworks]      │   │
│  │  [🔄 Deduplicate]       [📊 View Full Stats]        │   │
│  │                                                       │   │
│  └───────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌─ Tabs ──────────────────────────────────────────────┐   │
│  │ [Videos (15)] [Frameworks (12)] [Scripts (5)]       │   │
│  └───────────────────────────────────────────────────────┘   │
│                                                              │
│  ─────────────────────────────────────────────────────────  │
│  [Videos Tab Active]                                         │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Title                    | Duration | Chunks | [×]   │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │ Quantum Entanglement...  | 12:34    | 8      | [×]   │   │
│  │ Schrödinger's Cat        | 8:15     | 5      | [×]   │   │
│  │ Wave Function Collapse   | 15:22    | 11     | [×]   │   │
│  │ Superposition Explained  | 6:45     | 4      | [×]   │   │
│  │ Double Slit Experiment   | 10:11    | 7      | [×]   │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│                                     [+ Add Videos to KB]     │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

**[Frameworks Tab]**:
```
┌──────────────────────────────────────────────────────────┐
│  Filters: [All Categories ▾] [Min Usage ▾]  [Search...]  │
├──────────────────────────────────────────────────────────┤
│                                                           │
│  ┌───────────────────────────────────────────────────┐   │
│  │ 🎣 Awakening Contrast Hook               Used: 12 │   │
│  │ Category: Hook                                     │   │
│  │ Pattern: Contrasting familiar feelings with        │   │
│  │ profound transformation to create engagement       │   │
│  │                                                     │   │
│  │ [View Details] [Use in Generation →]               │   │
│  ├───────────────────────────────────────────────────┤   │
│  │ 🔄 Cycle Completion Structure             Used: 8 │   │
│  │ Category: Structure                                │   │
│  │ Pattern: Past experiences → lessons learned →      │   │
│  │ new beginning narrative arc                        │   │
│  │                                                     │   │
│  │ [View Details] [Use in Generation →]               │   │
│  └───────────────────────────────────────────────────┘   │
│                                                           │
│  (Empty state if no frameworks)                           │
│  ┌─────────────────────────────────────────────────────┐ │
│  │  🧠 No Frameworks Extracted Yet                     │ │
│  │                                                      │ │
│  │  Click "Extract Frameworks" above to analyze        │ │
│  │  storytelling patterns in your videos.              │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

**[Scripts Tab]**:
```
┌──────────────────────────────────────────────────────────┐
│  Filters: [Newest First ▾] [All Frameworks ▾] [Search...│
├──────────────────────────────────────────────────────────┤
│                                                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │ Awakening... │  │ Quantum...   │  │ Physics...   │   │
│  │              │  │              │  │              │   │
│  │ 323 words    │  │ 456 words    │  │ 512 words    │   │
│  │ $0.00048     │  │ $0.00062     │  │ $0.00059     │   │
│  │ 3 frameworks │  │ 2 frameworks │  │ 4 frameworks │   │
│  │              │  │              │  │              │   │
│  │ 2 days ago   │  │ 5 hours ago  │  │ 1 week ago   │   │
│  │              │  │              │  │              │   │
│  │ [View] [Copy]│  │ [View] [Copy]│  │ [View] [Copy]│   │
│  └──────────────┘  └──────────────┘  └──────────────┘   │
│                                                           │
│  (Empty state if no scripts)                              │
│  ┌─────────────────────────────────────────────────────┐ │
│  │  ✨ No Scripts Generated Yet                        │ │
│  │                                                      │ │
│  │  Click "Generate Content" above to create your      │ │
│  │  first AI-synthesized script from this KB.          │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

---

## Page 3: 🎬 Videos (Enhanced Current Design)

**Keep existing table, add filtering and detail view**:

```
┌─────────────────────────────────────────────────────────────┐
│  🎬 Videos                                                   │
├─────────────────────────────────────────────────────────────┤
│  Filters: [All Videos ▾] [Has Transcript ▾] [Search...]    │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Title             | Status    | Transcript | KBs  | → │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │ Quantum Entang... | ✓ Ready   | [Download] | 2    | → │   │
│  │ Schrödinger...    | ⏳ Process| [Generate] | 0    | → │   │
│  │ Wave Function...  | ✓ Ready   | [Download] | 1    | → │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

**Click [→] or video title → Slide-in panel**:
```
                        ┌────────────────────────────────┐
                        │ Video Details              [×] │
                        ├────────────────────────────────┤
                        │ Quantum Entanglement Explained │
                        │ Duration: 12:34                │
                        │ Channel: QuantumLabs           │
                        │                                │
                        │ Transcript: ✓ Available        │
                        │ Chunks: 8                      │
                        │ Frameworks: Not extracted      │
                        │                                │
                        │ Knowledge Bases (2):           │
                        │  • Quantum Physics             │
                        │  • Advanced Science            │
                        │                                │
                        │ [Add to KB ▾]                  │
                        │ [Download Transcript]          │
                        │ [View Chunks]                  │
                        │ [Extract Frameworks]           │
                        └────────────────────────────────┘
```

---

## Page 4: 🧠 AI Studio (NEW - Content Creation Workspace)

### Default View: Generation Form + Scripts Grid

```
┌─────────────────────────────────────────────────────────────┐
│  🧠 AI Studio                                                │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─ Generate Content ───────────────────────────────────┐   │
│  │                                                       │   │
│  │  Knowledge Base *                                     │   │
│  │  ┌───────────────────────────────────────────────┐   │   │
│  │  │ Quantum Physics                             ▾ │   │   │
│  │  └───────────────────────────────────────────────┘   │   │
│  │                                                       │   │
│  │  Topic / Prompt *                                     │   │
│  │  ┌───────────────────────────────────────────────┐   │   │
│  │  │ Write about quantum entanglement and its      │   │   │
│  │  │ implications for understanding reality        │   │   │
│  │  └───────────────────────────────────────────────┘   │   │
│  │                                                       │   │
│  │  Target Length: [━━━●━━━━━━] 500 words             │   │
│  │                  50          1000       2000          │   │
│  │                                                       │   │
│  │  Frameworks:                                          │   │
│  │  ┌───────────────────────────────────────────────┐   │   │
│  │  │ ⚙️ Auto-select top 3                        ▾ │   │   │
│  │  └───────────────────────────────────────────────┘   │   │
│  │  (Or click "Browse Frameworks" tab to select)        │   │
│  │                                                       │   │
│  │  Model: [GPT-4o-mini ▾]   Est. Cost: ~$0.0005       │   │
│  │                                                       │   │
│  │                         [✨ Generate Content]         │   │
│  │                                                       │   │
│  └───────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌─ Tabs ───────────────────────────────────────────────┐   │
│  │ [Generated Scripts (12)] [Framework Library]         │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  ─────────────────────────────────────────────────────────  │
│  [Generated Scripts Tab - Grid View]                         │
│                                                              │
│  Filter: [All KBs ▾] [Newest First ▾] [Search...]          │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Awakening... │  │ Quantum...   │  │ Physics...   │      │
│  │              │  │              │  │              │      │
│  │ KB: Spiritual│  │ KB: Quantum  │  │ KB: Quantum  │      │
│  │ 323 words    │  │ 456 words    │  │ 512 words    │      │
│  │ $0.00048     │  │ $0.00062     │  │ $0.00059     │      │
│  │ 3 frameworks │  │ 2 frameworks │  │ 4 frameworks │      │
│  │              │  │              │  │              │      │
│  │ 2 days ago   │  │ 5 hours ago  │  │ 1 week ago   │      │
│  │              │  │              │  │              │      │
│  │ [View] [Copy]│  │ [View] [Copy]│  │ [View] [Copy]│      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

**Click [View] on Script Card → Full-screen modal**:
```
┌──────────────────────────────────────────────────────────────┐
│  Awakening Your True Potential          [Copy] [Export ▾] [×]│
├──────────────────────────────────────────────────────────────┤
│  Knowledge Base: Spiritual Awakening                          │
│  Created: Nov 10, 2025 3:42 PM                                │
│                                                               │
│  ─────────────────────────────────────────────────────────── │
│                                                               │
│  📝 Hook                                                      │
│                                                               │
│  Have you ever felt like you were living on autopilot,       │
│  going through the motions of life without truly feeling     │
│  alive? That sudden shift you experience—when the mundane    │
│  becomes magical—is your soul waking up.                     │
│                                                               │
│  ─────────────────────────────────────────────────────────── │
│                                                               │
│  📄 Main Content                                              │
│                                                               │
│  Spiritual awakening is not a destination; it's a             │
│  continuous journey of self-discovery. As you begin to       │
│  peel back the layers of conditioning...                     │
│                                                               │
│  [Full content here - scrollable]                            │
│                                                               │
│  ─────────────────────────────────────────────────────────── │
│                                                               │
│  🎯 Conclusion                                                │
│                                                               │
│  As you embark on this journey, remember that every step     │
│  you take is a step towards your authentic self...           │
│                                                               │
│  ─────────────────────────────────────────────────────────── │
│                                                               │
│  💡 Key Points                                                │
│  • Spiritual awakening is a journey of continuous discovery  │
│  • Embracing discomfort is essential for growth              │
│  • Community and connection enhance the experience           │
│                                                               │
│  🧠 Frameworks Applied                                        │
│  • Awakening Contrast Hook (Hook)                            │
│  • Cycle Completion Structure (Structure)                    │
│  • Living Codes Technique (Technique)                        │
│                                                               │
│  📊 Metadata                                                  │
│  Words: 323 | Tokens: 1,716 | Cost: $0.000482               │
│  Model: GPT-4o-mini | Est. Duration: 2:30                   │
│                                                               │
│  [Export as .txt]  [Export as .md]  [Copy to Clipboard]     │
│                                                               │
└──────────────────────────────────────────────────────────────┘
```

**[Framework Library Tab]** (on AI Studio page):
```
┌─────────────────────────────────────────────────────────────┐
│  Framework Library                                           │
├─────────────────────────────────────────────────────────────┤
│  Filter: [All Categories ▾] [All KBs ▾] [Min Usage ▾]      │
│          [Search...]                                         │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ ☑ 🎣 Awakening Contrast Hook                Used: 12 │   │
│  │   Category: Hook | KB: Spiritual Awakening           │   │
│  │   Pattern: Contrasting familiar feelings with        │   │
│  │   profound transformation to create engagement       │   │
│  │                                                       │   │
│  │   [View Details]                                     │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │ ☐ 🔄 Cycle Completion Structure               Used: 8│   │
│  │   Category: Structure | KB: Spiritual Awakening      │   │
│  │   Pattern: Past experiences → lessons learned →      │   │
│  │   new beginning narrative arc                        │   │
│  │                                                       │   │
│  │   [View Details]                                     │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │ ☑ 💡 Living Codes Technique                   Used: 7│   │
│  │   Category: Technique | KB: Spiritual Awakening      │   │
│  │   Pattern: Complex spiritual ideas as metaphorical   │   │
│  │   "activation codes" for transformation              │   │
│  │                                                       │   │
│  │   [View Details]                                     │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  Selected (2): Awakening Contrast Hook, Living Codes        │
│                                                              │
│  [Use Selected in Generation (2) →]                         │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

**Click [View Details] on Framework → Modal**:
```
┌────────────────────────────────────────────────┐
│  🎣 Awakening Contrast Hook                [×] │
├────────────────────────────────────────────────┤
│  Category: Hook                                │
│  Knowledge Base: Spiritual Awakening           │
│  Used: 12 times                                │
│                                                │
│  Pattern Description:                          │
│  Contrasting familiar feelings with profound   │
│  transformation to create engagement. Opens    │
│  with relatable mundane experience, then       │
│  reframes it as soul awakening.                │
│                                                │
│  Examples:                                     │
│  1. "You think it's just a good day, but       │
│     it's your soul waking up"                  │
│                                                │
│  2. "That familiar feeling isn't contentment—  │
│     it's the universe preparing you for        │
│     transformation"                            │
│                                                │
│  When to Use:                                  │
│  • Opening hooks for spiritual content         │
│  • Reframing ordinary experiences              │
│  • Creating "aha" moments                      │
│                                                │
│  [Use in Next Generation]  [Close]             │
└────────────────────────────────────────────────┘
```

---

## Bottom Section: ⚙️ Stats & Settings (Collapsible)

**Collapsed State** (default):
```
┌─────────────────────────────────────────────────────────────┐
│  ...main content above...                                    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│  ⚙️ Stats & Settings                               [▽ Show] │
└─────────────────────────────────────────────────────────────┘
```

**Expanded State** (click [▽ Show]):
```
┌─────────────────────────────────────────────────────────────┐
│  ⚙️ Stats & Settings                               [△ Hide] │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─ API Costs ──────────────────────────────────────────┐   │
│  │  This Month: $1.23                                   │   │
│  │                                                       │   │
│  │  By Service:                                         │   │
│  │  • Framework Extraction: $0.45 (54 videos)           │   │
│  │  • Content Generation: $0.78 (162 scripts)           │   │
│  │                                                       │   │
│  │  [View Detailed Breakdown →]                         │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌─ Deduplication Stats ────────────────────────────────┐   │
│  │  Total Chunks: 234                                   │   │
│  │  Unique: 187 (80%)                                   │   │
│  │  Duplicates: 47 (20%)                                │   │
│  │  Space Saved: ~23 KB                                 │   │
│  │                                                       │   │
│  │  [Run Deduplication Now]                             │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌─ Settings ───────────────────────────────────────────┐   │
│  │  OpenAI API Key: ●●●●●●●●k3J  [Change]              │   │
│  │  RAGFlow URL: http://host...  [Test Connection]     │   │
│  │  RAGFlow API Key: ●●●●●●●●8080                       │   │
│  │                                                       │   │
│  │  Default Model: [GPT-4o-mini ▾]                      │   │
│  │  Default Script Length: [500 ▾] words                │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## Component Specifications

### KB Card Component
```javascript
<KBCard>
  props:
    - id: string
    - name: string
    - icon: emoji string
    - description: string (optional)
    - stats: {
        videos: number
        chunks: number
        frameworks: number
        scripts: number
      }
    - last_updated: datetime
    - onClick: function
  
  layout:
    - 280px x 320px
    - White background, border on hover
    - Icon at top (48px emoji)
    - Name (18px, bold, max 2 lines)
    - Stats grid (4 rows, icon + number)
    - Last updated (12px, gray)
    - "Open →" button (hidden until hover)
</KBCard>
```

### Script Card Component
```javascript
<ScriptCard>
  props:
    - id: string
    - title: string
    - kb_name: string
    - word_count: number
    - cost_usd: number
    - frameworks_used: number
    - created_at: datetime
    - onView: function
    - onCopy: function
  
  layout:
    - 260px x 280px
    - White background, shadow on hover
    - Title (16px, bold, max 2 lines)
    - KB badge (12px, gray pill)
    - Stats (word count, cost, frameworks)
    - Created timestamp
    - Action buttons (View, Copy)
</ScriptCard>
```

### Framework List Item Component
```javascript
<FrameworkListItem>
  props:
    - id: string
    - name: string
    - category: "Hook" | "Structure" | "Technique" | "Style"
    - pattern: string
    - usage_count: number
    - kb_name: string
    - selectable: boolean (for Framework Library tab)
    - selected: boolean
    - onSelect: function (optional)
    - onViewDetails: function
    - onUseInGeneration: function
  
  layout:
    - Full width, 120px height
    - Checkbox (if selectable)
    - Icon + Name (18px bold)
    - Category badge + KB name (12px gray)
    - Pattern preview (14px, max 2 lines)
    - Usage count badge (top right)
    - Action buttons (View Details, Use in Generation)
</FrameworkListItem>
```

---

## API Integration Map

### Knowledge Bases Page
- **KB Grid**: `GET /knowledge-bases` (list all)
- **Create KB**: `POST /knowledge-bases`
- **KB Card Stats**: Included in list response
- **Open KB**: Navigate to detail view (client-side)

### KB Detail Page
- **Load KB**: `GET /knowledge-bases/{kb_id}` (with stats)
- **Edit KB**: `PUT /knowledge-bases/{kb_id}`
- **Delete KB**: `DELETE /knowledge-bases/{kb_id}`
- **Videos Tab**: `GET /knowledge-bases/{kb_id}/videos`
- **Add Video**: `POST /knowledge-bases/{kb_id}/videos`
- **Remove Video**: `DELETE /knowledge-bases/{kb_id}/videos/{video_id}`
- **Frameworks Tab**: `GET /knowledge-bases/{kb_id}/frameworks`
- **Scripts Tab**: `GET /knowledge-bases/{kb_id}/scripts`
- **Extract Frameworks**: `POST /knowledge-bases/{kb_id}/extract-frameworks`
- **Deduplicate**: `POST /knowledge-bases/{kb_id}/deduplicate`

### Videos Page
- **Video List**: `GET /videos` (existing)
- **Video Detail**: `GET /videos/{video_id}` (new)
- **Add to KB**: `POST /knowledge-bases/{kb_id}/videos` (same as above)

### AI Studio Page
- **Generate Content**: `POST /knowledge-bases/{kb_id}/generate`
- **Scripts Grid**: `GET /knowledge-bases/{kb_id}/scripts` (filter by KB in dropdown)
- **Script Detail**: `GET /knowledge-bases/scripts/{script_id}`
- **Framework Library**: `GET /knowledge-bases/{kb_id}/frameworks` (all KBs, client-side filter)
- **Framework Detail**: Included in list response, display in modal

### Stats & Settings
- **API Costs**: Calculate client-side from scripts (sum `actual_cost_usd`)
- **Dedup Stats**: `GET /knowledge-bases/{kb_id}/deduplication-stats` (aggregate all KBs)
- **Test Connection**: `GET /health`

---

## Implementation Order (Phase 7)

### Phase 7a: Foundation (3 hours)
1. **Sidebar component** (240px, 4 links + collapsible)
2. **Base layout** (header + sidebar + main)
3. **KB Grid page** (fetch KBs, render cards)
4. **Create KB modal** (form + validation)
5. **KB Detail page scaffold** (header + quick actions + tabs)

### Phase 7b: AI Studio (3 hours)
6. **AI Studio page** (generation form + tabs)
7. **Generate Content** (form submission, loading state)
8. **Scripts Grid** (fetch + render script cards)
9. **Script Detail Modal** (full content + export buttons)
10. **Export functionality** (.txt, .md, clipboard)

### Phase 7c: KB Management (2 hours)
11. **KB Detail - Videos Tab** (list videos, add/remove)
12. **KB Detail - Scripts Tab** (show generated scripts)
13. **KB Detail - Frameworks Tab** (list frameworks)
14. **Add Video to KB** (slide-in form with video selector)

### Phase 7d: Framework Library + Stats (1 hour)
15. **Framework Library Tab** (on AI Studio, selectable list)
16. **Framework Detail Modal** (full pattern + examples)
17. **Stats & Settings Section** (collapsible, API costs + dedup)

**Total**: 9 hours

---

## Visual Design Notes

### Color Palette
- **Primary**: #3B82F6 (blue) - Buttons, links, active states
- **Success**: #10B981 (green) - Success badges, positive actions
- **Warning**: #F59E0B (orange) - Running states, warnings
- **Error**: #EF4444 (red) - Error badges, delete actions
- **Gray Scale**: #F9FAFB (bg), #E5E7EB (border), #6B7280 (text secondary)

### Typography
- **Headings**: Inter, bold, 18-24px
- **Body**: Inter, regular, 14-16px
- **Captions**: Inter, regular, 12px
- **Monospace**: JetBrains Mono (for code/IDs)

### Spacing
- **Section padding**: 24px
- **Card padding**: 16-20px
- **Element gap**: 12-16px
- **Tight spacing**: 8px

### Shadows
- **Card**: 0 1px 3px rgba(0,0,0,0.1)
- **Card hover**: 0 4px 12px rgba(0,0,0,0.15)
- **Modal**: 0 20px 40px rgba(0,0,0,0.25)

### Borders
- **Default**: 1px solid #E5E7EB
- **Hover**: 1px solid #3B82F6
- **Radius**: 8px (cards), 6px (buttons/inputs)

---

## Responsive Breakpoints (Phase 8+)

**Desktop** (default): 1200px+
- Full sidebar (240px)
- 3-column KB grid
- 3-column script grid

**Tablet**: 768-1199px
- Full sidebar (240px)
- 2-column KB grid
- 2-column script grid

**Mobile**: <768px (Phase 8)
- Hamburger menu sidebar
- 1-column grids
- Stacked forms

---

## Accessibility Notes

- **Keyboard Navigation**: Tab order, Enter/Space for actions
- **Screen Readers**: ARIA labels on icons, cards, forms
- **Focus States**: Visible focus rings on all interactive elements
- **Color Contrast**: WCAG AA minimum (4.5:1 for text)
- **Errors**: Clear error messages, inline validation

---

**Ready for implementation!** 🚀
