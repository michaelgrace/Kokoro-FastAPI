# Processing Metrics & Admin Monitoring Analysis

**Date**: November 13, 2025  
**Purpose**: Track video processing success/failure for admin insights

---

## Current Tracking Status

### ✅ What We're Already Tracking (Video Table)

#### Subtitle Availability
- `manual_sub_available` (bool) - YouTube has manual captions
- `auto_sub_available` (bool) - YouTube has auto-generated captions
- `selected_sub_kind` (enum) - Which type was used: manual/auto/whisper

#### Processing Metadata
- `source_format` (string) - Source format used: 'vtt', 'json3', 'whisper'
- `had_punctuation` (bool) - **CRITICAL**: Did source have good punctuation?
- `gpt_enhanced` (bool) - **CRITICAL**: Was GPT enhancement applied?
- `processing_time_ms` (int) - How long processing took
- `format_priority` (int) - Format selection rank (1=best quality)

#### Quality & Cost Tracking
- `estimated_tokens` (int) - Estimated tokens for GPT
- `estimated_cost_usd` (float) - Estimated cost
- `actual_tokens_used` (int) - Actual tokens from GPT API
- `duplicate_group` (string) - Groups duplicate transcripts

#### Timestamps
- `first_ingested_at` - When first downloaded
- `last_checked_at` - Last time we checked for updates
- `updated_at` - Last modification

### ✅ What We're Already Tracking (Job Table)

- `job_type` - video/playlist/channel
- `status` - queued/running/success/error/partial/canceled
- `error_message` - Failure reason
- `items_discovered` - How many videos found
- `items_processed` - How many completed
- `items_skipped` - How many skipped
- `requested_at`, `started_at`, `finished_at` - Timing

---

## ❌ What We're NOT Tracking (Gaps)

### Missing: Per-Video Failure Tracking

**Problem**: When a video fails, we don't have detailed failure info

**Current behavior:**
```python
# In _process_video:
try:
    self._process_video(db, url, job)
except Exception as e:
    job.items_skipped += 1  # Just increment counter
    db.commit()  # No details saved!
```

**What we lose:**
- Why did it fail? (no subtitles? API error? parsing error?)
- Which videos failed? (no record of failed video_id)
- When did it fail? (no timestamp)
- Can we retry? (no retry tracking)

### Missing: Enhancement Test Results

**Problem**: We track `had_punctuation` (pass/fail) but not WHY it failed

**Current tracking:**
```python
had_punctuation = has_good_punctuation(text)  # True/False
gpt_enhanced = False  # Was enhancement applied?
```

**What we lose:**
- **Quality score** (0-4 scale from our test)
- **Specific failures** (missing periods? no capitals? run-on sentences?)
- **Enhancement decision reason** (skipped due to cost? already good? failed?)
- **Before/after comparison** (how much did enhancement improve?)

### Missing: Transcription Source Tracking

**Problem**: We know source_format='whisper' but not LOCAL vs ONLINE

**Current tracking:**
```python
source_format = 'whisper'  # Generic
```

**What we lose:**
- Was it Faster-Whisper GPU (local)?
- Was it OpenAI Whisper API (online)?
- Did we fallback from local to online?
- Why did fallback happen?

### Missing: URL-Level Failure Analytics

**Problem**: No aggregate stats for channels/playlists

**Example questions we can't answer:**
- Which channels consistently have no subtitles?
- Which playlists have high failure rates?
- Are certain video types more likely to fail?
- Do older videos fail more often than recent ones?

---

## 📊 Recommended: Enhanced Tracking Model

### Option 1: Add Columns to Video Table (Simplest)

```python
class Video(Base):
    # ... existing fields ...
    
    # Enhanced failure tracking
    processing_status: Mapped[str | None] = mapped_column(
        String(32), nullable=True
    )  # 'success', 'failed', 'partial', 'skipped'
    
    failure_reason: Mapped[str | None] = mapped_column(
        String(128), nullable=True
    )  # 'no_subtitles', 'api_error', 'parsing_error', 'quality_check_failed'
    
    retry_count: Mapped[int] = mapped_column(
        Integer, default=0
    )  # How many times we've tried
    
    last_retry_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    
    # Enhanced quality tracking
    punctuation_quality_score: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )  # 0-4 from quality check
    
    enhancement_reason: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )  # 'already_good', 'improved', 'failed', 'skipped_cost'
    
    # Enhanced source tracking
    whisper_source: Mapped[str | None] = mapped_column(
        String(32), nullable=True
    )  # 'local_gpu', 'online_api', 'fallback'
    
    whisper_fallback_reason: Mapped[str | None] = mapped_column(
        String(128), nullable=True
    )  # Why we fell back to online
```

**Pros:**
- ✅ Simple to implement (add columns, update code)
- ✅ Easy to query (single table)
- ✅ Minimal schema changes

**Cons:**
- ❌ Video table gets bigger
- ❌ Not normalized (some duplication)

---

### Option 2: New ProcessingLog Table (Better for Analytics)

```python
class ProcessingLog(Base):
    """Detailed processing log for admin analytics"""
    __tablename__ = "processing_logs"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    video_id: Mapped[str] = mapped_column(String(32), ForeignKey("videos.video_id"), nullable=False, index=True)
    job_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("jobs.id"), nullable=True, index=True)
    
    # Processing stage tracking
    stage: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True
    )  # 'download', 'subtitle_fetch', 'quality_check', 'enhancement', 'upload'
    
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True
    )  # 'success', 'failed', 'skipped', 'warning'
    
    # Details
    message: Mapped[str | None] = mapped_column(Text, nullable=True)  # Human-readable message
    details: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON blob with extra data
    
    # Quality metrics (for enhancement stage)
    quality_score_before: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quality_score_after: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Performance metrics
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    # Source tracking
    source: Mapped[str | None] = mapped_column(String(64), nullable=True)  # 'youtube_manual', 'youtube_auto', 'whisper_local', 'whisper_online'
    fallback_from: Mapped[str | None] = mapped_column(String(64), nullable=True)  # If we fell back
    
    # Timestamp
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)


# Example logs for a single video:
"""
video_id='abc123', stage='subtitle_fetch', status='success', 
  source='youtube_manual', message='Found manual VTT captions'

video_id='abc123', stage='quality_check', status='warning', 
  quality_score_before=2, message='Poor punctuation (2/4)'

video_id='abc123', stage='enhancement', status='success', 
  quality_score_after=4, tokens_used=1234, cost_usd=0.000067, 
  message='Enhanced with GPT-4o-mini'

video_id='abc123', stage='upload', status='success', 
  message='Uploaded to RAGFlow'
"""
```

**Pros:**
- ✅ **Best for analytics** - Rich event history
- ✅ **Detailed tracking** - Every stage logged
- ✅ **No video table bloat** - Separate concern
- ✅ **Time-series data** - Can analyze trends
- ✅ **Easy to query** - "Show me all enhancement failures this week"

**Cons:**
- ❌ More complex to implement
- ❌ Requires more storage (but worth it)

---

## 📈 Recommended Admin Screens

### Screen 1: Processing Dashboard

**Metrics to show:**
```
Today's Stats:
  Videos Processed: 45
  Success Rate: 87% (39 success, 6 failed)
  Avg Processing Time: 23s
  Total Cost: $0.43
  
Quality Enhancement:
  Already Good: 12 (27%)
  Enhanced: 27 (60%)
  Failed Quality Check: 6 (13%)
  
Subtitle Sources:
  YouTube Manual: 18 (40%)
  YouTube Auto: 15 (33%)
  Whisper Local: 8 (18%)
  Whisper Online (fallback): 4 (9%)
```

### Screen 2: Failure Analysis

**Table showing failed videos:**
```
| Video ID | Title | Failure Reason | Retry Count | Last Attempt |
|----------|-------|----------------|-------------|--------------|
| abc123   | ...   | no_subtitles   | 2           | 10 mins ago  |
| def456   | ...   | api_timeout    | 1           | 1 hour ago   |
| ghi789   | ...   | quality_low    | 0           | 2 hours ago  |
```

**Filters:**
- Failure reason dropdown
- Date range
- Channel/playlist filter
- Retry count (show only failed multiple times)

### Screen 3: Quality Insights

**Charts:**
- Quality score distribution (histogram of 0-4 scores)
- Enhancement success rate over time
- Cost per video over time
- Processing time by source type

**Top lists:**
- Channels with best quality (highest avg score)
- Channels with worst quality (needs manual review?)
- Most expensive videos to process (why?)

### Screen 4: Channel/Playlist Analytics

**Aggregate stats per channel:**
```
| Channel | Videos | Success Rate | Avg Quality | Preferred Source | Avg Cost |
|---------|--------|--------------|-------------|------------------|----------|
| Chan A  | 45     | 95%          | 3.8/4       | Manual subs      | $0.001   |
| Chan B  | 23     | 65%          | 2.1/4       | Auto subs        | $0.005   |
| Chan C  | 12     | 100%         | 4.0/4       | Manual subs      | $0.000   |
```

---

## 🎯 Recommendation

**Implement Option 2 (ProcessingLog table) because:**

1. **You asked about tracking** - This gives you EVERYTHING
2. **Admin screen ready** - Perfect data structure for analytics
3. **Troubleshooting** - Can see exact failure point
4. **Optimization** - Identify patterns (why do some channels fail?)
5. **Cost tracking** - Per-stage costs for budgeting
6. **Quality insights** - See enhancement effectiveness

**Implementation complexity:**
- Add 1 new table (15 minutes)
- Add logging calls in ingest.py (30 minutes)
- Create admin API endpoints (1 hour)
- Build admin UI screens (2-4 hours)

**Total: ~4 hours for complete admin monitoring system**

---

## 📋 Implementation TODO List

### Phase 1: Backend Tracking (NOW - Before UI work)
- [ ] Add `ProcessingLog` model to `models.py`
- [ ] Add helper method: `log_processing_event(stage, status, details)`
- [ ] Update `_process_video()` to log each stage:
  - [ ] Log subtitle fetch (source type, success/fail)
  - [ ] Log quality check (score, pass/fail)
  - [ ] Log enhancement decision (reason)
  - [ ] Log RAGFlow upload (success/fail)
- [ ] Update `_transcribe_video()` to log:
  - [ ] Log Whisper mode (local vs online)
  - [ ] Log fallback events
  - [ ] Log transcription success/fail
- [ ] Migration script: Create processing_logs table

### Phase 2: Admin API Endpoints (AFTER UI work)
- [ ] `GET /admin/stats/today` - Dashboard metrics
- [ ] `GET /admin/failures` - Failed videos list
- [ ] `GET /admin/quality/insights` - Quality analytics
- [ ] `GET /admin/channels/stats` - Per-channel aggregates
- [ ] `GET /admin/logs?video_id=` - Detailed logs for one video

### Phase 3: Admin UI (LATER - After MVP)
- [ ] Create admin section in interface package
- [ ] Processing Dashboard screen
- [ ] Failure Analysis screen
- [ ] Quality Insights screen (charts)
- [ ] Channel Analytics screen

---

## 💡 Quick Wins (Easy Additions to Current Code)

Even without ProcessingLog table, we can improve tracking NOW:

### Add to Video table (5 minutes):
```python
# Add these 3 fields to Video model:
processing_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
failure_reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
whisper_source: Mapped[str | None] = mapped_column(String(32), nullable=True)
```

### Update _process_video (10 minutes):
```python
try:
    # ... existing code ...
    video.processing_status = 'success'
except NoSubtitlesError:
    video.processing_status = 'failed'
    video.failure_reason = 'no_subtitles'
except Exception as e:
    video.processing_status = 'failed'
    video.failure_reason = str(e)[:128]
```

**This gives you basic failure tracking TODAY with minimal effort!**

---

## 🎬 Your Call

**Immediate decision needed:**

1. **Minimal (5 min)**: Add 3 fields to Video table for basic tracking?
2. **Complete (4 hrs)**: Implement full ProcessingLog system?
3. **Later**: Add to backlog, focus on UI now?

**My recommendation**: Do #1 NOW (5 minutes), then #2 AFTER UI is working. This gives you some tracking immediately while we finish the UI, then we can build proper admin screens later.

**What do you want to do?** 🤔
