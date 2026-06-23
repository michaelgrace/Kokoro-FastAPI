# Admin Monitoring System - TODO

**Priority**: After MVP UI is working  
**Estimated Time**: 4 hours total  
**Value**: Complete visibility into processing quality, failures, costs

---

## ✅ Phase 1: Basic Tracking (COMPLETED - Nov 13, 2025)

Added 3 fields to Video table:
- `processing_status` - success/failed/partial/skipped
- `failure_reason` - no_subtitles/api_error/parsing_error/etc
- `whisper_source` - local_gpu/online_api/fallback

**Code changes:**
- Models: Added 3 columns with index on processing_status
- Migration: `add_tracking_fields.py` (16 existing videos set to 'success')
- Ingest service: Updated exception handler to track failures
- Ingest service: Set processing_status='success' on completion
- Transcribe service: Track whisper_source (local_gpu/online_api/fallback)

**Current capabilities:**
```sql
-- Query failed videos
SELECT video_id, title, failure_reason, updated_at 
FROM videos 
WHERE processing_status = 'failed' 
ORDER BY updated_at DESC;

-- Count by failure reason
SELECT failure_reason, COUNT(*) 
FROM videos 
WHERE processing_status = 'failed' 
GROUP BY failure_reason;

-- Track Whisper usage
SELECT whisper_source, COUNT(*) 
FROM videos 
WHERE whisper_source IS NOT NULL 
GROUP BY whisper_source;
```

---

## 🔜 Phase 2: ProcessingLog Table (TODO - Post-MVP)

### Table Design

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
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON blob
    
    # Quality metrics (for enhancement stage)
    quality_score_before: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quality_score_after: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Performance metrics
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[float | None] = mapped_column(Integer, nullable=True)
    
    # Source tracking
    source: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fallback_from: Mapped[str | None] = mapped_column(String(64), nullable=True)
    
    # Timestamp
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)
```

### Backend Tasks

**Models & Migration** (30 minutes):
- [ ] Add ProcessingLog model to `api/models.py`
- [ ] Create migration script `add_processing_logs.py`
- [ ] Run migration
- [ ] Test with sample inserts

**Logging Helper** (15 minutes):
- [ ] Add helper method to IngestService:
  ```python
  def _log_processing_event(
      self, db: Session, video_id: str, job_id: str,
      stage: str, status: str, message: str = None,
      quality_before: int = None, quality_after: int = None,
      duration_ms: int = None, tokens_used: int = None,
      cost_usd: float = None, source: str = None,
      fallback_from: str = None, details: dict = None
  ):
      log = ProcessingLog(
          video_id=video_id,
          job_id=job_id,
          stage=stage,
          status=status,
          message=message,
          quality_score_before=quality_before,
          quality_score_after=quality_after,
          duration_ms=duration_ms,
          tokens_used=tokens_used,
          cost_usd=cost_usd,
          source=source,
          fallback_from=fallback_from,
          details=json.dumps(details) if details else None
      )
      db.add(log)
  ```

**Update _process_video** (45 minutes):
- [ ] Log subtitle fetch:
  ```python
  # After subtitle fetch
  self._log_processing_event(
      db, video_id, job.id,
      stage='subtitle_fetch',
      status='success',
      message=f'Found {chosen_kind.value} subtitles',
      source=f'youtube_{chosen_kind.value}'
  )
  ```

- [ ] Log quality check:
  ```python
  # After has_good_punctuation check
  quality_score = ... # Extract from quality check
  self._log_processing_event(
      db, video_id, job.id,
      stage='quality_check',
      status='warning' if not had_punctuation else 'success',
      message=f'Quality score: {quality_score}/4',
      quality_score_before=quality_score
  )
  ```

- [ ] Log enhancement:
  ```python
  # After GPT enhancement
  self._log_processing_event(
      db, video_id, job.id,
      stage='enhancement',
      status='success',
      message='Enhanced with GPT-4o-mini',
      quality_score_after=4,
      tokens_used=actual_tokens_used,
      cost_usd=estimated_cost_usd,
      duration_ms=processing_time_ms
  )
  ```

- [ ] Log RAGFlow upload:
  ```python
  # After upload to RAGFlow
  self._log_processing_event(
      db, video_id, job.id,
      stage='upload',
      status='success',
      message=f'Uploaded to RAGFlow dataset {dataset_id}'
  )
  ```

**Update _transcribe_video** (15 minutes):
- [ ] Log Whisper transcription:
  ```python
  # After transcription
  self._log_processing_event(
      db, video_id, job.id,
      stage='transcription',
      status='success',
      message=f'Transcribed using {whisper_source_used}',
      source=whisper_source_used,
      fallback_from='local_gpu' if whisper_source_used == 'fallback' else None,
      duration_ms=transcription_time_ms
  )
  ```

---

## 🔜 Phase 3: Admin API Endpoints (TODO - Post-MVP)

**Estimated time**: 1 hour

### Dashboard Stats
```python
@router.get("/admin/stats/today")
def get_today_stats(db: Session = Depends(get_db)):
    """Dashboard metrics for today"""
    today = datetime.now().date()
    
    # Videos processed today
    videos = db.query(Video).filter(
        Video.updated_at >= today
    ).all()
    
    total = len(videos)
    success = sum(1 for v in videos if v.processing_status == 'success')
    failed = sum(1 for v in videos if v.processing_status == 'failed')
    
    # Enhancement stats
    already_good = sum(1 for v in videos if not v.gpt_enhanced and v.had_punctuation)
    enhanced = sum(1 for v in videos if v.gpt_enhanced)
    
    # Source stats
    manual = sum(1 for v in videos if v.selected_sub_kind == SubtitleKind.manual)
    auto = sum(1 for v in videos if v.selected_sub_kind == SubtitleKind.auto)
    whisper_local = sum(1 for v in videos if v.whisper_source == 'local_gpu')
    whisper_online = sum(1 for v in videos if v.whisper_source == 'online_api')
    
    # Cost stats
    total_cost = sum(v.estimated_cost_usd or 0 for v in videos)
    avg_time = sum(v.processing_time_ms or 0 for v in videos) / total if total > 0 else 0
    
    return {
        "total": total,
        "success": success,
        "failed": failed,
        "success_rate": success / total if total > 0 else 0,
        "avg_time_sec": avg_time / 1000,
        "total_cost_usd": total_cost,
        "enhancement": {
            "already_good": already_good,
            "enhanced": enhanced,
            "failed": failed
        },
        "sources": {
            "youtube_manual": manual,
            "youtube_auto": auto,
            "whisper_local": whisper_local,
            "whisper_online": whisper_online
        }
    }
```

### Failure List
```python
@router.get("/admin/failures")
def get_failures(
    limit: int = 50,
    reason: str = None,
    db: Session = Depends(get_db)
):
    """Get list of failed videos"""
    query = db.query(Video).filter(
        Video.processing_status == 'failed'
    )
    
    if reason:
        query = query.filter(Video.failure_reason == reason)
    
    videos = query.order_by(Video.updated_at.desc()).limit(limit).all()
    
    return {
        "total": query.count(),
        "failures": [
            {
                "video_id": v.video_id,
                "title": v.title,
                "failure_reason": v.failure_reason,
                "updated_at": v.updated_at.isoformat(),
                "channel_id": v.channel_id,
                "url": v.source_url
            }
            for v in videos
        ]
    }
```

### Quality Insights
```python
@router.get("/admin/quality/insights")
def get_quality_insights(
    days: int = 7,
    db: Session = Depends(get_db)
):
    """Quality analytics over time"""
    cutoff = datetime.now() - timedelta(days=days)
    
    # Get all processing logs with quality scores
    logs = db.query(ProcessingLog).filter(
        ProcessingLog.stage == 'quality_check',
        ProcessingLog.created_at >= cutoff
    ).all()
    
    # Calculate distribution
    scores = [log.quality_score_before for log in logs if log.quality_score_before]
    distribution = {
        0: sum(1 for s in scores if s == 0),
        1: sum(1 for s in scores if s == 1),
        2: sum(1 for s in scores if s == 2),
        3: sum(1 for s in scores if s == 3),
        4: sum(1 for s in scores if s == 4)
    }
    
    avg_score = sum(scores) / len(scores) if scores else 0
    
    return {
        "period_days": days,
        "total_videos": len(scores),
        "avg_quality_score": avg_score,
        "distribution": distribution,
        "enhancement_rate": sum(1 for s in scores if s < 3) / len(scores) if scores else 0
    }
```

### Channel Analytics
```python
@router.get("/admin/channels/stats")
def get_channel_stats(
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Per-channel statistics"""
    from sqlalchemy import func
    
    stats = db.query(
        Video.channel_id,
        Video.channel_name,
        func.count().label('total_videos'),
        func.sum(case((Video.processing_status == 'success', 1), else_=0)).label('success_count'),
        func.avg(Video.processing_time_ms).label('avg_time_ms'),
        func.sum(Video.estimated_cost_usd).label('total_cost')
    ).group_by(
        Video.channel_id, Video.channel_name
    ).having(
        Video.channel_id.isnot(None)
    ).order_by(
        func.count().desc()
    ).limit(limit).all()
    
    return {
        "channels": [
            {
                "channel_id": s.channel_id,
                "channel_name": s.channel_name,
                "total_videos": s.total_videos,
                "success_rate": s.success_count / s.total_videos if s.total_videos > 0 else 0,
                "avg_time_sec": (s.avg_time_ms or 0) / 1000,
                "total_cost_usd": s.total_cost or 0
            }
            for s in stats
        ]
    }
```

### Video Detail
```python
@router.get("/admin/logs/{video_id}")
def get_video_logs(video_id: str, db: Session = Depends(get_db)):
    """Detailed processing logs for one video"""
    logs = db.query(ProcessingLog).filter(
        ProcessingLog.video_id == video_id
    ).order_by(ProcessingLog.created_at).all()
    
    return {
        "video_id": video_id,
        "total_logs": len(logs),
        "logs": [
            {
                "stage": log.stage,
                "status": log.status,
                "message": log.message,
                "quality_before": log.quality_score_before,
                "quality_after": log.quality_score_after,
                "duration_ms": log.duration_ms,
                "tokens_used": log.tokens_used,
                "cost_usd": log.cost_usd,
                "source": log.source,
                "created_at": log.created_at.isoformat()
            }
            for log in logs
        ]
    }
```

---

## 🔜 Phase 4: Admin UI (TODO - Much Later)

**Estimated time**: 2-4 hours  
**Priority**: LOW (after MVP is stable)

### Screen 1: Dashboard (`/admin/dashboard`)
- Today's stats card (videos processed, success rate, cost)
- Enhancement breakdown pie chart
- Source types bar chart
- Recent failures list (last 10)

### Screen 2: Failures (`/admin/failures`)
- Filterable table of failed videos
- Columns: Video ID, Title, Reason, Time, Retry Button
- Filters: Reason dropdown, Date range
- Bulk retry action

### Screen 3: Quality Insights (`/admin/quality`)
- Quality score histogram (0-4 distribution)
- Enhancement rate over time (line chart)
- Cost per video trend
- Processing time by source type

### Screen 4: Channels (`/admin/channels`)
- Channel leaderboard table
- Columns: Channel, Videos, Success Rate, Avg Quality, Avg Cost
- Sort by any column
- Click to drill down into channel details

### Screen 5: Video Detail (`/admin/video/{id}`)
- Video metadata
- Processing timeline (visual)
- Stage-by-stage logs
- Quality scores (before/after)
- Cost breakdown

---

## Testing Plan

### Unit Tests
- [ ] Test ProcessingLog model creation
- [ ] Test _log_processing_event helper
- [ ] Test admin API endpoints with sample data

### Integration Tests
- [ ] Test full video processing with logging
- [ ] Verify logs created for each stage
- [ ] Test failure scenarios create logs
- [ ] Test admin endpoints return correct data

### Manual Testing
- [ ] Process 5 videos, verify logs
- [ ] Force 2 failures, verify failure logs
- [ ] View admin dashboard
- [ ] Check quality insights
- [ ] Test failure retry flow

---

## Success Criteria

**Phase 2 Complete When:**
- [ ] ProcessingLog table exists
- [ ] Every video creates 4-5 logs (subtitle_fetch, quality_check, enhancement, upload)
- [ ] Failures create error logs
- [ ] Can query logs by video_id, stage, status

**Phase 3 Complete When:**
- [ ] All 5 admin endpoints work
- [ ] Dashboard shows real-time stats
- [ ] Failures endpoint returns correct data
- [ ] Quality insights show distributions
- [ ] Channel stats aggregate correctly

**Phase 4 Complete When:**
- [ ] Admin UI accessible at /admin
- [ ] All 5 screens functional
- [ ] Charts render correctly
- [ ] Filtering works
- [ ] Mobile responsive

---

## Notes

**Why ProcessingLog over Video fields?**
- Time-series data (see trends over time)
- Detailed stage tracking (know exactly where failures happen)
- Quality evolution (see before/after scores)
- Cost breakdown (per-stage costs for optimization)
- Admin troubleshooting (full processing history)

**Why NOT do this now?**
- MVP focus is UI + core functionality
- Basic tracking (Phase 1) covers immediate needs
- Admin visibility is nice-to-have, not blocking
- 4 hours is better spent on user-facing features

**When to revisit?**
- After MVP launch (Nov 8)
- After 100+ videos processed (need data to analyze)
- When failures become hard to troubleshoot
- When cost tracking becomes critical

---

**Created**: November 13, 2025  
**Status**: Phase 1 COMPLETE, Phase 2-4 TODO  
**Next Review**: After MVP launch
