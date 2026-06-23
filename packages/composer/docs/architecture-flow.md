# YouTube → RAGFlow Pipeline Architecture Options

## Current State Analysis

### What We Have:
1. **yt-dlp (downloader)**: Extracts YouTube captions (VTT/JSON3) with smart format priority
2. **api-docling**: GPU-accelerated service that can process PDFs, audio (WAV, MP3), video (MP4), and enhance text
3. **RAGFlow**: Knowledge base destination (not yet integrated)

### Current Quality Detection:
- **Good Punctuation** (score 3/4+): Capital letters, periods, commas, proper sentence length
- **Poor Punctuation** (score <3/4): Missing punctuation, no capitals, run-on text

---

## Architecture Option 1: Direct Bypass (Current Implicit Design)

```
┌──────────┐
│ YouTube  │
└────┬─────┘
     │
     ▼
┌──────────────────────────────────────────────────────────────┐
│ yt-dlp (downloader)                                          │
│ - Smart format priority (manual VTT > auto VTT > JSON3)      │
│ - Punctuation quality detection (4-point scoring)            │
│ - Cost estimation                                            │
└────┬─────────────────────────────────────────────────────────┘
     │
     ▼
     Decision Point: Quality Check
     │
     ├─── Good Punctuation (100% in our test) ────┐
     │                                            │
     │                                            ▼
     │                                    ┌────────────────┐
     │                                    │ RAGFlow        │
     │                                    │ (Direct)       │
     │                                    └────────────────┘
     │
     └─── Poor Punctuation (0% in our test)
          │
          ▼
     ┌──────────────┐
     │ GPT-3.5      │  ← NOT IMPLEMENTED YET
     │ (Punctuation)│
     └──────┬───────┘
            │
            ▼
     ┌────────────────┐
     │ RAGFlow        │
     └────────────────┘
```

**Pros:**
- Simple, efficient for high-quality content (educational YouTube)
- Low cost ($0.0045/video avg)
- No unnecessary processing

**Cons:**
- GPT punctuation not implemented yet
- Doesn't leverage Docling's capabilities
- Only handles YouTube captions

---

## Architecture Option 2: Docling as Enhancement Gateway

```
┌──────────┐
│ YouTube  │
└────┬─────┘
     │
     ▼
┌──────────────────────────────────────────────────────────────┐
│ yt-dlp (downloader)                                          │
│ - Smart format priority                                      │
│ - Punctuation quality detection                              │
│ - Cost estimation                                            │
└────┬─────────────────────────────────────────────────────────┘
     │
     ▼
     Decision Point: Quality Check
     │
     ├─── Good Punctuation ─────────────────────────┐
     │                                              │
     │                                              ▼
     │                                      ┌────────────────┐
     │                                      │ RAGFlow        │
     │                                      │ (Direct)       │
     │                                      └────────────────┘
     │
     └─── Poor Punctuation
          │
          ▼
     ┌──────────────────────────────────────────────────┐
     │ api-docling                                      │
     │ - Text enhancement (punctuation, formatting)     │
     │ - GPU-accelerated processing                     │
     │ - Structured document output                     │
     └──────┬───────────────────────────────────────────┘
            │
            ▼
     ┌────────────────┐
     │ RAGFlow        │
     │ (Enhanced)     │
     └────────────────┘
```

**Pros:**
- Leverage Docling's GPU for text enhancement (faster than GPT?)
- Unified enhancement pipeline
- Docling can provide structured output (better for RAGFlow?)

**Cons:**
- Need to verify Docling can enhance plain text (it's designed for documents)
- Additional network hop
- Might be overkill for simple punctuation

---

## Architecture Option 3: Docling as Multi-Modal Gateway (RECOMMENDED)

```
                    ┌─────────────────────────────────────────────┐
                    │ Content Sources                             │
                    └───┬─────────────────┬───────────────────────┘
                        │                 │
         ┌──────────────┘                 └─────────────────┐
         │                                                  │
         ▼                                                  ▼
┌─────────────────┐                              ┌──────────────────────┐
│ YouTube         │                              │ Other Sources        │
│ (yt-dlp)        │                              │ - PDFs               │
└────┬────────────┘                              │ - Audio files (WAV)  │
     │                                           │ - Videos (MP4)       │
     ▼                                           │ - Documents          │
Decision: Has Captions?                          └──────┬───────────────┘
     │                                                  │
     ├─── YES ──────────────────────┐                   │
     │                              │                   │
     │                              ▼                   │
     │                     Quality Check                │
     │                              │                   │
     │                              ▼                   ▼
     │              ┌────────────────────────────────────────────┐
     │              │ Good Punctuation     Poor Punctuation      │
     │              │ (Bypass)             (Enhance)             │
     │              └────┬─────────────────────┬─────────────────┘
     │                   │                     │
     │                   │    ┌────────────────┘
     │                   │    │
     │                   ▼    ▼
     │              ┌──────────────────────────────────┐
     │              │ api-docling (Enhancement Layer)  │
     │              │ - Text punctuation/formatting    │
     │              │ - Document parsing (PDF)         │
     │              │ - Audio transcription (Whisper)  │
     │              │ - Video transcription            │
     │              │ - Structured output              │
     │              └──────┬───────────────────────────┘
     │                     │
     └─── NO (no captions) │
           │               │
           └───────────────┘
                   │
                   ▼
          ┌────────────────┐
          │ RAGFlow        │
          │ - Knowledge DB │
          │ - Vector store │
          └────────────────┘
```

**Decision Tree:**

1. **YouTube Video Processing:**
   ```
   IF has_manual_captions AND good_punctuation:
       → RAGFlow (Direct) ✅ FAST PATH
   
   ELIF has_auto_captions AND poor_punctuation:
       → Docling (enhance text) → RAGFlow
   
   ELIF no_captions:
       → Docling (Whisper transcription) → RAGFlow
   ```

2. **Non-YouTube Content:**
   ```
   PDF → Docling (parse) → RAGFlow
   MP3/WAV → Docling (Whisper) → RAGFlow
   MP4 (local) → Docling (Whisper) → RAGFlow
   ```

**Pros:**
- ✅ Optimal path for high-quality YouTube (bypass Docling)
- ✅ Unified processing for all other content types
- ✅ Docling handles what it's built for (documents, audio, video files)
- ✅ Cost-efficient (bypass when possible)
- ✅ Extensible to non-YouTube sources

**Cons:**
- More complex routing logic
- Need to implement Docling text enhancement endpoint

---

## Implementation Recommendations

### Phase 1: YouTube Fast Path (Now) ✅
```python
# In downloader/api/services/ingest.py (after line 569)

if settings.ragflow_enabled:
    if had_punctuation:
        # Direct path for good quality
        await upload_to_ragflow_direct(
            video_id=video_id,
            text=raw_text,
            metadata={
                'source': 'youtube',
                'video_id': video_id,
                'channel_id': channel_id,
                'title': title,
                'quality': 'high',
                'format': source_format,
                'cost_saved': estimated_cost_usd  # Show we skipped GPT
            }
        )
    else:
        # Enhancement needed - defer to Docling
        await send_to_docling_for_enhancement(
            video_id=video_id,
            text=raw_text,
            callback_url=f"{settings.api_base}/videos/{video_id}/enhanced"
        )
```

### Phase 2: Docling Enhancement (Next)
```python
# New endpoint in api-docling

POST /api/enhance-text
{
    "text": "raw transcript without punctuation",
    "source_id": "video_id",
    "callback_url": "http://downloader-api/videos/{id}/enhanced"
}

Response:
{
    "enhanced_text": "Properly punctuated text with formatting.",
    "processing_time_ms": 123,
    "method": "gpt-3.5-turbo",  # or "llama-local" etc
    "actual_cost_usd": 0.004
}
```

### Phase 3: Multi-Modal Support (Future)
```python
# Extend downloader to accept different input types

POST /jobs/
{
    "job_type": "video",  # or "audio", "pdf", "document"
    "url": "...",          # YouTube URL
    # OR
    "file_upload": true,   # Local file
    "source_type": "mp4"   # Bypass yt-dlp, go straight to Docling
}
```

---

## Cost & Performance Comparison

### Scenario: 100 YouTube Educational Videos

| Path | Processing | Quality | Cost | Time |
|------|-----------|---------|------|------|
| **Direct → RAGFlow** | yt-dlp only | High (manual captions) | $0.45 | ~20 min |
| **yt-dlp → Docling → RAGFlow** | +Text enhancement | Medium (auto captions) | $0.75 | ~30 min |
| **yt-dlp → GPT → RAGFlow** | +GPT API | Medium | $1.20 | ~25 min |

### Scenario: Mixed Content (50 YouTube + 50 PDFs)

| Source | Path | Cost |
|--------|------|------|
| YouTube (good captions) | Direct → RAGFlow | $0.23 |
| YouTube (poor/no captions) | → Docling → RAGFlow | $0.30 |
| PDFs | → Docling → RAGFlow | $0.15 |
| **Total** | | **$0.68** |

---

## Recommended Next Steps

1. **Implement RAGFlow Direct Upload** (15 min)
   - Add `upload_to_ragflow()` function in ingest.py
   - Use RAGFlow API to create knowledge base entries
   - Include metadata (video_id, channel, quality, cost)

2. **Create Docling Text Enhancement Endpoint** (30 min)
   - Add POST /api/enhance-text to api-docling
   - Use GPT-3.5-turbo or local LLM for punctuation
   - Return enhanced text + actual cost

3. **Add Smart Routing Logic** (15 min)
   - IF good_punctuation → RAGFlow direct
   - ELIF poor_punctuation → Docling → RAGFlow
   - Track which path used in database

4. **Test End-to-End** (10 min)
   - Process playlist with mixed quality
   - Verify both paths work
   - Compare costs and results

Total Implementation Time: ~70 minutes

---

## Questions to Consider

1. **Docling Text Enhancement**: Can Docling enhance plain text effectively, or is it overkill? Maybe just use GPT-3.5-turbo directly?

2. **RAGFlow Document Structure**: Does RAGFlow prefer:
   - Plain text with metadata?
   - Structured documents (Markdown, JSON)?
   - Chunked text with embeddings pre-calculated?

3. **Cost vs Quality Trade-off**: For poor quality auto-captions, is it worth:
   - $0.004 for GPT enhancement (small improvement)?
   - Or just accept lower quality and save cost?

4. **Future Multi-Modal**: When will you need PDF/audio processing? Should we prioritize that or focus on YouTube pipeline first?
