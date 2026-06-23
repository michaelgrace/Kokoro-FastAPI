# Knowledge Base & Chat Provisioning Configuration

**Last Updated**: December 2, 2025  
**Status**: AUTHORITATIVE - All provisioning code MUST match these values

---

## Overview

When a user creates a Knowledge Base via our UI, we automatically provision:
1. **RAGFlow Dataset** (Knowledge Base) - stores and indexes documents
2. **Seed Document** - small TXT file to enable Chat creation (RAGFlow requirement)
3. **RAGFlow Chat** (Assistant) - enables "Explore Ideas" mode queries
4. **User Document** (optional) - uploaded PDF/DOCX/TXT/MD processed async

**Why Seed Document?** RAGFlow requires at least one parsed document before a Chat can be created. We upload a tiny seed document (~200 bytes) that parses in seconds, enabling immediate Chat provisioning.

This document defines the **exact configuration values** that must be used.

---

## Frontend Integration Flow

### Scenario 1: Create NEW KB with Document Upload
```
┌─────────────────────────────────────────────────────────────────┐
│ Step 1: Create KB (synchronous, ~10 seconds)                    │
├─────────────────────────────────────────────────────────────────┤
│ POST /knowledge-bases                                           │
│ Body: { name, display_name, description }                       │
│                                                                 │
│ Backend does:                                                   │
│   1. Create RAGFlow Dataset                                     │
│   2. Upload seed document                                       │
│   3. Wait for seed parse (polls ~10s)                          │
│   4. Create RAGFlow Chat                                        │
│   5. Save KB to database                                        │
│                                                                 │
│ Response: { id, ragflow_dataset_id, ragflow_chat_id, ... }     │
│                                                                 │
│ UI Feedback: "Creating knowledge base..." spinner               │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 2: Upload Document (async, returns immediately)            │
├─────────────────────────────────────────────────────────────────┤
│ POST /files/upload/document                                     │
│ Form: { file: <PDF>, kb_id: <id from step 1> }                 │
│                                                                 │
│ Response: { job_id, status: "queued" }                         │
│                                                                 │
│ UI Feedback: "Document uploaded, processing..." with job_id     │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 3: Poll Job Status (optional, for progress feedback)       │
├─────────────────────────────────────────────────────────────────┤
│ GET /jobs/{job_id}                                              │
│                                                                 │
│ Response: { status: "processing" | "completed" | "error" }     │
│                                                                 │
│ UI Feedback:                                                    │
│   - "processing" → Show progress spinner                        │
│   - "completed" → "Document ready! You can now query the KB"   │
│   - "error" → Show error message                                │
└─────────────────────────────────────────────────────────────────┘
```

### Scenario 2: Upload Document to EXISTING KB
```
┌─────────────────────────────────────────────────────────────────┐
│ Step 1: Upload Document (async)                                 │
├─────────────────────────────────────────────────────────────────┤
│ POST /files/upload/document                                     │
│ Form: { file: <PDF>, kb_id: <existing kb id> }                 │
│                                                                 │
│ Response: { job_id, status: "queued" }                         │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 2: Poll Job Status                                         │
├─────────────────────────────────────────────────────────────────┤
│ GET /jobs/{job_id}                                              │
│                                                                 │
│ (Same polling as above)                                         │
└─────────────────────────────────────────────────────────────────┘
```

### UI Feedback Requirements

| Phase | Duration | User Feedback |
|-------|----------|---------------|
| KB Creation | ~10s | Spinner: "Creating knowledge base..." |
| Document Upload | <1s | "Document uploaded, processing..." |
| Document Parsing | 30s-5min | Progress: "Processing document..." (poll job) |
| Complete | - | "Ready! You can now query your knowledge base" |
| Error | - | Show error message, retry option |

### Polling Implementation (Frontend)

```typescript
// Example polling logic
async function pollJobStatus(jobId: string, onProgress: (status: string) => void) {
  const maxAttempts = 60; // 5 minutes max (5s intervals)
  
  for (let i = 0; i < maxAttempts; i++) {
    const response = await fetch(`/jobs/${jobId}`);
    const job = await response.json();
    
    onProgress(job.status);
    
    if (job.status === 'completed') {
      return { success: true };
    }
    if (job.status === 'error') {
      return { success: false, error: job.error_message };
    }
    
    await sleep(5000); // Poll every 5 seconds
  }
  
  return { success: false, error: 'Timeout waiting for document processing' };
}
```

---

## Dataset (Knowledge Base) Configuration

**Code Location**: `api/routes/knowledge_bases.py` → `create_kb()` endpoint  
**RAGFlow Function**: `ragflow_client.create_dataset()`

### Required Settings

| Setting | Value | Rationale |
|---------|-------|-----------|
| `embedding_model` | `text-embedding-3-small@OpenAI` | Stability - proven to work, 1536 dims, compatible with existing index |
| `chunk_method` | `naive` | API value for "General" in RAGFlow UI - handles PDFs + TXT |
| `chunk_token_num` | `1280` | Balanced for mixed content - larger than default 512, smaller than max 1536 |
| `layout_recognize` | `DeepDOC` | Best PDF parser - extracts structure (headers, sections) |
| `delimiter` | `\n` | Natural paragraph boundaries |
| `html4excel` | `false` | Cleaner text extraction from Excel |
| `auto_keywords` | `4` | Extract 4 keywords per chunk for better retrieval |
| `auto_questions` | `2` | Generate 2 questions per chunk for better retrieval |
| `topn_tags` | `3` | Top 3 tags for categorization |
| `raptor.use_raptor` | `false` | Disabled - adds latency, not needed for most KBs |
| `graphrag.use_graphrag` | `false` | Disabled - heavy compute, enable per-KB if needed |

**CRITICAL**: `chunk_method` must be `"naive"` (not `"general"`). The RAGFlow UI shows "General" but the API requires `"naive"`.

### Full parser_config Object

```python
parser_config={
    "chunk_token_num": 1280,
    "layout_recognize": "DeepDOC",
    "delimiter": "\n",
    "html4excel": False,
    "auto_keywords": 4,
    "auto_questions": 2,
    "topn_tags": 3,
    "raptor": {"use_raptor": False},
    "graphrag": {"use_graphrag": False}
}
```

---

## Chat (Assistant) Configuration

**Code Location**: `api/utils/ragflow.py` → `create_chat()` method  
**Called From**: `api/routes/knowledge_bases.py` after dataset creation

### Required Settings

| Setting | Value | Rationale |
|---------|-------|-----------|
| `llm_model` | `gpt-4o-mini@OpenAI` | Verified working in RAGFlow (Gemini not configured) |
| `rerank_model` | `rerank-english-v3.0` | Cohere rerank (no @Cohere suffix in API!) |
| `similarity_threshold` | `0.2` | Permissive - retrieves more context |
| `top_n` | `8` | Balanced retrieval (~1200 words of context) |
| `keywords_similarity_weight` | `0.3` (sent) | 30% keyword / 70% semantic. **Known issue**: RAGFlow stores `0.7` on creation, need PUT to fix |
| `show_quote` | `true` | Show source citations |
| `refine_multiturn` | `true` | Better multi-turn conversations |

### Full Payload Structure

```python
payload = {
    "name": f"{kb_display_name} Chat",
    "dataset_ids": [dataset_id],
    "description": f"Chat assistant for {kb_display_name} knowledge base",
    "llm": {
        "model_name": "gpt-4o-mini@OpenAI"  # Verified working in RAGFlow
    },
    "prompt": {
        "similarity_threshold": 0.2,
        "top_n": 8,
        "show_quote": True,
        "refine_multiturn": True,
        "rerank_model": "rerank-english-v3.0",  # No @Cohere suffix!
        "empty_response": "Sorry! No relevant content was found in the knowledge base!",
        "opener": "Hi! I'm your assistant. What can I do for you?",
        "keywords_similarity_weight": 0.3,  # Note: RAGFlow may override to 0.7
        "tts": False,
        "variables": [{"key": "knowledge", "optional": False}],
        "prompt": "<system prompt - see code>"
    }
}
```

---

## Validation Checklist

After creating a KB via UI, verify in RAGFlow UI:

### Dataset Settings (Configuration → Chunk Method tab)
- [ ] Embedding model: `text-embedding-3-small` (NOT large)
- [ ] Chunk size: `1280` (NOT 512)
- [ ] PDF parser: `DeepDoc`
- [ ] Auto-keyword: `4` (NOT 0)
- [ ] Auto-question: `2` (NOT 0)

### Chat Settings (Chat → Settings)
- [ ] LLM: `gemini-2.5-pro-preview-05-06@Gemini` (NOT gpt-4o-mini)
- [ ] Rerank model: `rerank-english-v3.0@Cohere` (NOT empty)
- [ ] Similarity threshold: `0.2`
- [ ] Top N: `8`
- [ ] Keywords weight: `0.3`

---

## Why These Values?

### Embedding Model: Small vs Large
- `text-embedding-3-small` (1536 dims) - Proven stable, excellent results with Cohere rerank
- `text-embedding-3-large` (3072 dims) - Marginal theoretical improvement, caused OpenSearch index issues
- **Decision**: Use small for stability. Cohere rerank compensates for any quality gap.

### Chunk Size: 1280
- Default 512 is too small for transcript content
- Max 1536 risks losing context boundaries
- 1280 is balanced middle ground for mixed content (PDFs + transcripts)

### Auto-Keywords/Questions
- Enhances retrieval quality significantly
- 4 keywords + 2 questions per chunk is balanced (not too noisy, not too sparse)
- Zero values defeat the purpose of these quality features

### Rerank Model: Cohere
- Re-ranking is where real relevance improvement happens
- Cohere's `rerank-english-v3.0` is production-grade
- Without rerank, you're relying solely on embedding similarity

---

## Change History

| Date | Change | Reason |
|------|--------|--------|
| Dec 2, 2025 | Changed `chunk_method` from `"general"` to `"naive"` | RAGFlow API rejects "general" - must use "naive" for UI "General" |
| Dec 2, 2025 | Set embedding_model to `text-embedding-3-small` | Stability - large caused OpenSearch index issues |
| Dec 2, 2025 | Added explicit rerank_model | Was empty string, Cohere rerank essential for quality |
| Dec 2, 2025 | Created this document | Configuration drift causing repeated issues |

---

## Code Files to Update

1. **`api/routes/knowledge_bases.py`** ✅ FIXED
   - Added `embedding_model="text-embedding-3-small@OpenAI"`
   - Changed `chunk_method` from `"general"` to `"naive"`

2. **`api/utils/ragflow.py`** ✅ FIXED
   - Changed `rerank_model` default from `""` to `"rerank-english-v3.0@Cohere"`

---

## RAGFlow API vs UI Value Mapping

| UI Display | API Value | Notes |
|------------|-----------|-------|
| General | `naive` | Default general-purpose parser |
| Q&A | `qa` | Question-answer format |
| Resume | `resume` | CV/resume parsing |
| Manual | `manual` | Technical manual parsing |
| Table | `table` | Tabular data |
| Paper | `paper` | Academic paper |
| Book | `book` | Book chapters |
| Laws | `laws` | Legal documents |
| Presentation | `presentation` | Slides |
| One | `one` | Single chunk per doc |
| Tag | `tag` | Tag-based |

**IMPORTANT**: Always use API values in code, not UI display names.
