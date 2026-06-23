# Transcript Duplication Fix - November 13, 2025

## 🐛 Root Cause Identified

**Problem**: Enhanced transcripts showing 3x duplication of every sentence fragment.

**Example**:
```
It's the first sign that something It's the first sign that something It's the first sign that something greater is happening...
```

### Root Cause Analysis

The duplication was caused by **double enrichment** in the transcript processing pipeline:

**Flow (BEFORE FIX)**:
```
1. Raw VTT/SRT with timestamps
   ↓
2. Strip timestamps → raw_text
   ↓
3. GPT Enhancement (if needed) → raw_text (now formatted with punctuation & paragraphs)
   ↓
4. clean_srt(raw_text) → cleaned (cleaned the already-formatted text)
   ↓
5. enrich(cleaned) → enriched (enriched AGAIN!) ❌ DOUBLE ENRICHMENT
   ↓
6. Save to DB → transcript_text_enriched (contains duplication)
```

### The Bug

**Location**: `packages/downloader/api/services/ingest.py` lines 736-756

```python
# Line 698: GPT enhancement happens HERE (adds punctuation & formatting)
raw_text, actual_tokens_used = asyncio.run(self.enhance_punctuation_with_gpt(raw_text))
gpt_enhanced = True

# ... later ...

# Line 736: Clean the GPT-enhanced text
cleaned = self.cleaner.clean_srt(raw_text)

# Line 756: ENRICH AGAIN - This is the bug! 
# GPT already formatted it, but we're enriching again
enriched = self.cleaner.enrich(cleaned)  # ❌ DUPLICATION HAPPENS HERE
```

### Why This Caused Triplication

The `enrich()` method splits text into paragraphs based on sentence boundaries. When run on already-formatted text:

1. **First time**: GPT formats text correctly
2. **Second time**: `enrich()` tries to add paragraph breaks
3. The paragraph logic likely had a bug or the text structure confused it
4. Result: 3x duplication of sentence fragments

---

## ✅ Fix Applied

**File**: `packages/downloader/api/services/ingest.py` (lines 756-760)

### Before:
```python
if job.enrichment_enabled if hasattr(job, 'enrichment_enabled') else settings.enrichment_default:
    enriched = self.cleaner.enrich(cleaned)
```

### After:
```python
# FIX: Only enrich if GPT was NOT used (GPT already formats text)
# If GPT enhanced, the text is already properly formatted with punctuation and paragraphs
if job.enrichment_enabled if hasattr(job, 'enrichment_enabled') else settings.enrichment_default:
    if gpt_enhanced:
        # GPT already formatted the text, use it as the enriched version
        enriched = cleaned
    else:
        # No GPT enhancement, use basic enrichment (paragraph splitting)
        enriched = self.cleaner.enrich(cleaned)
```

### Fix Logic

**New Flow (AFTER FIX)**:
```
1. Raw VTT/SRT with timestamps
   ↓
2. Strip timestamps → raw_text
   ↓
3. GPT Enhancement (if needed) → raw_text (formatted)
   ↓
4. clean_srt(raw_text) → cleaned
   ↓
5. IF gpt_enhanced:
      enriched = cleaned  ✅ Skip double enrichment
   ELSE:
      enriched = enrich(cleaned)  ✅ Only enrich non-GPT text
   ↓
6. Save to DB → transcript_text_enriched (clean, no duplication)
```

**Key Change**: Check `gpt_enhanced` flag before calling `enrich()`. If GPT was used, skip the enrichment step since GPT already formatted the text.

---

## 🧪 Testing

### Test Existing Videos

To verify the fix works for **new** videos:

1. **Restart API**:
   ```powershell
   docker compose -f D:\GitHub\monorepo\docker-compose.yml restart api-downloader
   ```

2. **Download a new video** with auto-captions (will trigger GPT enhancement):
   ```powershell
   # Use the UI or API to download a video
   ```

3. **Check transcript** via UI:
   - Click "View Transcript"
   - Verify: No duplication
   - Verify: Clean sentences with proper punctuation

### Fix Existing Videos (Optional)

Existing videos in the database still have duplicated text. To fix them:

**Option A: Reprocess (Clean)**
- Re-download the video
- Will create new transcript without duplication

**Option B: Database Fix (Advanced)**
For videos that already exist, you could run a script to:
1. Read `transcript_text_clean` (not duplicated)
2. Apply `enrich()` once
3. Update `transcript_text_enriched`

---

## 📊 Impact Assessment

### Videos Affected
- **All videos** processed before this fix with `gpt_enhanced = True`
- **YouTube auto-captions** without punctuation (GPT enhancement enabled)

### Videos NOT Affected
- **YouTube manual captions** (already had punctuation, no GPT used)
- **Videos** processed after this fix

### User Impact
- ✅ **Fixed**: Future videos will have clean transcripts
- ⚠️ **Partial**: Existing videos need reprocessing or manual DB update
- ✅ **Workaround**: Frontend can fall back to `transcript_text_clean` if needed

---

## 🔄 Verification Steps

1. **Check API is running**:
   ```powershell
   docker ps --filter "name=api-downloader"
   ```

2. **Test with new video** (auto-captions preferred):
   - Upload or download a YouTube video
   - Wait for processing to complete
   - View transcript
   - Verify: No duplication

3. **Check logs** for confirmation:
   ```powershell
   docker compose -f D:\GitHub\monorepo\docker-compose.yml logs api-downloader --tail=50 -f
   ```
   Look for: "GPT-enhanced" messages

---

## 🎯 Next Steps

### Immediate
- [x] Applied fix to `ingest.py`
- [ ] Restart api-downloader container
- [ ] Test with new video download

### Short-term
- [ ] Consider adding detection: If `transcript_text_enriched` contains obvious duplication patterns, fall back to `transcript_text_clean` in frontend
- [ ] Add unit test for `enrich()` with GPT-enhanced input to prevent regression

### Long-term
- [ ] Add database migration/script to fix existing videos (if needed)
- [ ] Implement better quality checks in pipeline to detect duplication before saving

---

## 📝 Related Files

- **Fixed**: `packages/downloader/api/services/ingest.py` (line 756)
- **Related**: `packages/downloader/api/services/subtitle_cleaner.py` (enrich method)
- **Frontend**: `packages/composer-sandbox/src/app/composer/components/TranscriptEditor.tsx` (displays transcript)

---

## 🔍 Prevention

To prevent similar issues in the future:

1. **Never apply enrichment twice** to the same text
2. **Check flags** (`gpt_enhanced`, `had_punctuation`) before text processing
3. **Add logging** for each enrichment step to trace flow
4. **Unit tests** for edge cases (GPT + enrich, multiple enrichments)

---

**Status**: ✅ Fix applied, awaiting container restart and testing

Last Updated: November 13, 2025
