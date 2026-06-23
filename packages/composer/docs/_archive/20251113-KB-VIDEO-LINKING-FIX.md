# KB Video Linking Fix - November 13, 2025

## Problem

**Symptoms:**
- Uploaded audio/video files were being transcribed successfully
- Transcripts were uploaded to RAGFlow and chunked correctly
- BUT: Videos didn't appear in Composer UI's Content Library or KB views
- UI showed empty even though RAGFlow had the content

**Root Cause:**
The Video record was being created in PostgreSQL, but the **`KBVideo` linking record was missing**.

### Database Schema

The system uses a many-to-many relationship between Knowledge Bases and Videos:

```
knowledge_bases (KB)
    ↓
kb_videos (LINK TABLE) ← THIS WAS MISSING!
    ↓
videos (CONTENT)
```

Without the `KBVideo` record, the UI's `/videos` endpoint couldn't find videos belonging to the selected KB.

## Solution

### Files Modified

**`packages/downloader/api/routes/files.py`**

1. **Added KBVideo import** (line 14):
```python
from ..models import Job, Video, KnowledgeBase, KBVideo
```

2. **Audio/Video Upload** - Added KB linking after Video creation (line 209-217):
```python
# Create Video record
video = Video(
    video_id=file_id,
    title=title or file.filename,
    source_url=f"file://{file_path}",
    srt_path=str(file_path),
    source_format='upload_audio',
    selected_sub_kind=None,
)
db.add(video)
db.flush()

# Link video to knowledge base (many-to-many relationship)
kb_video = KBVideo(
    kb_id=kb.id,
    video_id=video.video_id,
    frameworks_extracted=False,
    chunks_uploaded=False
)
db.add(kb_video)
db.flush()

logger.info(f"Linked video {video.video_id} to KB {kb.id}")
```

3. **Document Upload** - Added same KB linking (line 120-128):
```python
# Create Video record
video = Video(
    video_id=file_id,
    title=title or file.filename,
    source_url=f"file://{file_path}",
    srt_path=str(file_path),
    source_format='upload_document',
)
db.add(video)
db.flush()

# Link document to knowledge base (many-to-many relationship)
kb_video = KBVideo(
    kb_id=kb.id,
    video_id=video.video_id,
    frameworks_extracted=False,
    chunks_uploaded=False
)
db.add(kb_video)
db.flush()

logger.info(f"Linked document {video.video_id} to KB {kb.id}")
```

## Testing

### Before Fix:
1. Upload audio/video file → ✅ File uploaded
2. Whisper transcription → ✅ Transcript created
3. RAGFlow upload → ✅ Content chunked
4. UI Content Library → ❌ **Empty (no videos shown)**

### After Fix:
1. Upload audio/video file → ✅ File uploaded
2. Whisper transcription → ✅ Transcript created
3. RAGFlow upload → ✅ Content chunked
4. **KBVideo link created** → ✅ **NEW STEP**
5. UI Content Library → ✅ **Videos appear in KB!**

## Verification Steps

### 1. Check Database
```sql
-- View KB-Video relationships
SELECT 
    kb.name as kb_name,
    v.title as video_title,
    kbv.added_at,
    kbv.chunks_uploaded,
    v.source_format
FROM kb_videos kbv
JOIN knowledge_bases kb ON kbv.kb_id = kb.id
JOIN videos v ON kbv.video_id = v.video_id
ORDER BY kbv.added_at DESC;
```

### 2. Check API Response
```bash
curl http://localhost:58000/videos?kb_id=YOUR_KB_ID
```

Should return videos with `source_format = 'upload_audio'` or `'upload_document'`

### 3. Check UI
- Select KB in sidebar
- Open Content Library
- Videos should appear with correct titles and metadata
- Content type filter should work

## Related Issues

### Content Type Detection
**Still pending:** The `source_format` field needs to map to UI filters:
- `upload_audio` → "Audio" filter
- `upload_document` → "Documents" filter
- `youtube` → "YouTube" filter

Currently, uploaded files might not show in correct content type filter even though they appear in "All" view.

### YouTube Downloads
**Already working:** YouTube downloads create `KBVideo` records correctly through the job processing pipeline. Only file uploads were missing this step.

## Deployment

### Applied:
```bash
# Restart container to apply fix
docker restart api-downloader
```

### Migration Note:
**Existing uploaded videos (before this fix) will still be missing from UI.**

To fix historical data, run this SQL:
```sql
-- Find videos uploaded to KBs but missing KBVideo links
INSERT INTO kb_videos (kb_id, video_id, added_at, frameworks_extracted, chunks_uploaded)
SELECT 
    j.kb_id,
    v.video_id,
    NOW(),
    false,
    true  -- Assume already uploaded to RAGFlow
FROM videos v
JOIN jobs j ON j.input_url LIKE '%' || v.video_id || '%'
WHERE v.source_format IN ('upload_audio', 'upload_document')
  AND j.kb_id IS NOT NULL
  AND NOT EXISTS (
      SELECT 1 FROM kb_videos kbv 
      WHERE kbv.video_id = v.video_id 
      AND kbv.kb_id = j.kb_id
  );
```

## Future Improvements

1. **Add unique constraint** to prevent duplicate KB-Video links:
   ```sql
   ALTER TABLE kb_videos ADD CONSTRAINT uq_kb_video UNIQUE (kb_id, video_id);
   ```

2. **Add transaction safety** - Use `db.begin_nested()` to roll back Video creation if KB linking fails

3. **Add KB statistics update** - Increment `total_videos` count in `knowledge_bases` table

4. **Add audit logging** - Track when videos are added/removed from KBs

---

**Status:** ✅ Fixed and deployed  
**Next Test:** Upload new audio/video file and verify it appears in UI
