# REAL Root Cause - RAGFlow Upload Bug

## 🎯 The Actual Bug

**Problem**: RAGFlow was receiving `raw_text` which contained extraction artifacts and hadn't been cleaned.

### The Flow (BROKEN):

```
1. Extract from VTT/SRT → raw_text (may have duplicates from subtitle format)
2. GPT enhancement → modifies raw_text in-place
3. clean_srt(raw_text) → cleaned (removes duplicates, normalizes whitespace)
4. enrich(cleaned) → enriched (adds paragraphs)
5. Save to DB: transcript_text_clean = cleaned, transcript_text_enriched = enriched
6. RAGFlow upload: content = raw_text  ❌ WRONG! Using uncleaned text!
```

### The Bug Location

**File**: `packages/downloader/api/services/ingest.py` line 875

**Before (BROKEN)**:
```python
ragflow_success = upload_video_to_ragflow(
    dataset_id=kb.ragflow_dataset_id,
    video_id=video_id,
    title=title,
    content=raw_text,  # ❌ Contains duplicates and artifacts
    metadata={...}
)
```

**After (FIXED)**:
```python
# Use enriched text (if available) or cleaned text, NOT raw_text
# raw_text may contain duplicates or formatting issues from subtitle extraction
upload_content = enriched if enriched else cleaned

ragflow_success = upload_video_to_ragflow(
    dataset_id=kb.ragflow_dataset_id,
    video_id=video_id,
    title=title,
    content=upload_content,  # ✅ Clean, deduplicated text
    metadata={...}
)
```

## Why This Happened

1. **Original design**: `raw_text` was meant to be the "source of truth"
2. **Evolution**: We added GPT enhancement that modifies `raw_text` in-place
3. **Bug introduction**: RAGFlow continued using `raw_text` after we added `clean_srt()` step
4. **Result**: RAGFlow got GPT-enhanced text that HADN'T been through deduplication

## The Fix

Upload the **cleaned and enriched** text to RAGFlow, not the raw text.

**Priority**:
1. `enriched` - If enrichment was enabled (has paragraph breaks)
2. `cleaned` - If enrichment disabled (fallback, still deduplicated)

## Testing

**User**: Please upload another video to the same or new KB and verify:
1. No duplication in RAGFlow KB
2. Clean, readable text with proper punctuation
3. Paragraph breaks (if enriched)

---

Last Updated: November 13, 2025
