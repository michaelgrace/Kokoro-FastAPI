# Quick Win: Basic Processing Tracking

**Date**: November 13, 2025  
**Time**: 5 minutes implementation  
**Status**: ✅ DEPLOYED

---

## What We Added

### 3 New Fields to Video Table

```sql
-- Track processing success/failure
processing_status VARCHAR(32)  -- 'success', 'failed', 'partial', 'skipped'

-- Capture failure details
failure_reason VARCHAR(128)    -- 'no_subtitles', 'api_error', 'parsing_error', etc

-- Track Whisper source (local GPU vs online API)
whisper_source VARCHAR(32)     -- 'local_gpu', 'online_api', 'fallback'
```

### Code Changes

**models.py** (3 lines):
```python
processing_status: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
failure_reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
whisper_source: Mapped[str | None] = mapped_column(String(32), nullable=True)
```

**ingest.py - Success tracking** (1 line):
```python
# At end of _process_video, before db.add(video)
video.processing_status = 'success'
```

**ingest.py - Failure tracking** (15 lines):
```python
except Exception as e:
    self.logger.error(f"Failed to process {url}: {e}")
    job.items_skipped += 1
    
    # Track failure in video record
    try:
        video_id = self._extract_video_id(url)
        video = db.get(Video, video_id)
        if video:
            video.processing_status = 'failed'
            error_str = str(e).lower()
            if 'subtitle' in error_str:
                video.failure_reason = 'no_subtitles'
            elif 'api' in error_str:
                video.failure_reason = 'api_error'
            elif 'parse' in error_str:
                video.failure_reason = 'parsing_error'
            else:
                video.failure_reason = str(e)[:128]
    except Exception:
        pass  # Don't fail on failure tracking
    
    db.commit()
```

**ingest.py - Whisper source tracking** (4 lines):
```python
# In _transcribe_video, after determining which API to use
whisper_source_used = 'local_gpu'  # or 'online_api' or 'fallback'

# Later, when updating video record
v.whisper_source = whisper_source_used
```

---

## Migration Results

```
🔧 Adding tracking fields to videos table...
  ✅ Added processing_status column
  ✅ Added failure_reason column
  ✅ Added whisper_source column
  ✅ Created index on processing_status
  ✅ Set 16 existing videos to 'success' status

✅ Migration complete!
```

---

## Usage Examples

### Query Failed Videos
```sql
-- All failures
SELECT video_id, title, failure_reason, updated_at 
FROM videos 
WHERE processing_status = 'failed' 
ORDER BY updated_at DESC;

-- Specific failure type
SELECT * FROM videos WHERE failure_reason = 'no_subtitles';
```

### Failure Statistics
```sql
-- Count by failure reason
SELECT failure_reason, COUNT(*) as count
FROM videos 
WHERE processing_status = 'failed' 
GROUP BY failure_reason
ORDER BY count DESC;
```

### Whisper Usage
```sql
-- Track Whisper source distribution
SELECT whisper_source, COUNT(*) as count
FROM videos 
WHERE whisper_source IS NOT NULL 
GROUP BY whisper_source;

-- Find fallback cases
SELECT video_id, title, channel_name
FROM videos 
WHERE whisper_source = 'fallback';
```

### Success Rate
```sql
-- Overall success rate
SELECT 
    COUNT(*) as total,
    SUM(CASE WHEN processing_status = 'success' THEN 1 ELSE 0 END) as success,
    ROUND(100.0 * SUM(CASE WHEN processing_status = 'success' THEN 1 ELSE 0 END) / COUNT(*), 2) as success_rate
FROM videos
WHERE processing_status IS NOT NULL;
```

---

## What This Enables

### Immediate Visibility
- ✅ **See failures**: Know which videos failed and why
- ✅ **Debug faster**: Failure reasons point to root cause
- ✅ **Track Whisper**: See local vs online usage (cost implications)

### Future Admin Dashboard
- Dashboard stats (success rate, failure breakdown)
- Failure list with filters
- Whisper cost analysis (local = free, online = paid)
- Channel quality insights

---

## Next Steps

1. **Test with real playlists** - Smart enumeration + tracking
2. **Monitor failures** - Check logs after test runs
3. **Build admin UI** - When MVP is stable (see TODO-ADMIN-MONITORING.md)

---

## Files Modified

- ✅ `api/models.py` - Added 3 fields
- ✅ `api/services/ingest.py` - Added tracking logic (3 places)
- ✅ `api/migrations/add_tracking_fields.py` - Migration script
- ✅ Restarted container - Code loaded

---

## Related Documentation

- **Full analysis**: `PROCESSING-METRICS-ANALYSIS.md`
- **Future work**: `TODO-ADMIN-MONITORING.md` (ProcessingLog table, admin endpoints, UI)

---

**Total time**: 5 minutes  
**Lines changed**: ~25 lines  
**Impact**: Complete failure tracking + Whisper source visibility  
**Ready for**: UI testing with playlist enumeration
