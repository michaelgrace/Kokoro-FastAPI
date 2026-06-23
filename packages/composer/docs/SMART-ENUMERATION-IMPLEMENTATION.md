# Smart Enumeration & Rate Limiting Implementation Plan

**Date**: November 13, 2025  
**Status**: Ready for Implementation

## Overview

Implementing 3-tier rate limiting and smart enumeration to:
1. Find N new videos from playlists/channels (skip duplicates intelligently)
2. Prevent abuse (per-user, per-URL, global limits)
3. Protect service from YouTube throttling
4. Queue admin requests instead of blocking

---

## Implementation Status

### ✅ Completed

1. **Configuration** (`.env` + `config.py`)
   - Added smart enumeration settings (multiplier, absolute cap)
   - Added per-user rate limits (hourly, daily)
   - Added per-URL rate limits (hourly, daily)
   - Added global rate limits (protect IP)
   - Added admin bypass setting

2. **Database Models** (`models.py`)
   - `RateLimit` table for tracking limits
   - `AdminQueue` table for queued requests
   - Proper indexes for performance

3. **Rate Limiter Service** (`services/rate_limiter.py`)
   - 3-tier rate limit checks
   - Admin queueing system
   - Cleanup utilities
   - Comprehensive error messages

4. **User Documentation** (`docs/USER-RATE-LIMITS.md`)
   - Complete usage guide
   - Rate limit reference
   - Tips and best practices
   - FAQ section

### 🔨 Next Steps

1. **Modify `ingest.py` - Smart Enumeration**
   - Update `_enumerate()` to scan more videos than requested
   - Filter duplicates in-memory (check DB)
   - Return statistics (found X new, skipped Y duplicates)
   - Apply max_items_limit cap

2. **Modify `ingest.py` - Rate Limit Integration**
   - Check rate limits before enumeration
   - Check rate limits before downloads
   - Handle RateLimitExceeded exception
   - Queue admin requests on limit

3. **Modify `routes/jobs.py` - API Updates**
   - Add user_id parameter (default: "default")
   - Add is_admin parameter (from headers/auth)
   - Call rate limiter service
   - Return structured response with rate limit info
   - Handle queued requests

4. **Update `KBBuildModal.tsx` - UI Feedback**
   - Show "Found X new, downloading Y" message
   - Display rate limit remaining counts
   - Show "No new videos" toast
   - Handle rate limit errors gracefully

5. **Database Migration**
   - Create rate_limits table
   - Create admin_queue table
   - Add indexes

6. **Testing**
   - Test smart enumeration (finds new videos)
   - Test rate limiting (blocks at limits)
   - Test admin queueing (bypasses limits)
   - Test duplicate filtering

---

## Smart Enumeration Logic

### Current Flow (Problem)

```python
# User requests 3 videos from playlist
enumerate(playlist) → [video1, video2, video3, ...]
take_first(3) → [video1, video2, video3]
check_db(videos) → all exist → skip all → download 0 ❌
```

### New Flow (Solution)

```python
# User requests 3 videos, max_items_limit=10
requested = min(3, 10) = 3
enumerate_count = min(3 * 5, 100) = 15  # multiplier=5, cap=100

enumerate(playlist) → [video1...video15]  # Get larger pool
existing_ids = db.query(video_ids in [...])  # Batch check DB
new_videos = [v for v in videos if v.id not in existing_ids]  # Filter
to_download = new_videos[:3]  # Take first N new

if len(to_download) == 3:
    return {"found": len(new_videos), "downloading": 3, "remaining": len(new_videos) - 3}
elif len(to_download) > 0:
    return {"found": len(to_download), "downloading": len(to_download), "remaining": 0}
else:
    return {"found": 0, "message": "No new videos available"}
```

### Key Changes

1. **Enumerate more than requested**
   ```python
   enumerate_count = min(
       requested * settings.enumeration_multiplier,
       settings.max_enumeration_absolute
   )
   ```

2. **Batch duplicate check**
   ```python
   existing_ids = db.execute(
       select(Video.video_id).where(
           and_(
               Video.user_id == user_id,  # Per-user tracking
               Video.video_id.in_(enumerated_ids)
           )
       )
   ).scalars().all()
   ```

3. **Filter in-memory**
   ```python
   new_videos = [v for v in enumerated if v['id'] not in existing_ids]
   videos_to_download = new_videos[:requested]
   ```

---

## Rate Limiting Integration

### Checks Before Enumeration

```python
# In create_job endpoint or ingest service
from ..services.rate_limiter import RateLimiterService, RateLimitExceeded

rate_limiter = RateLimiterService(db)

try:
    # Check all query limits
    limit_status = rate_limiter.check_query_limits(
        url=job.input_url,
        user_id=user_id,
        is_admin=is_admin
    )
    
    if limit_status['queued']:
        # Admin request queued
        queue_id = rate_limiter.queue_admin_request(
            user_id=user_id,
            request_type=job.job_type.value,
            request_url=job.input_url,
            request_params={'max_items': job.max_items, 'kb_id': job.kb_id}
        )
        return {
            'status': 'queued',
            'message': limit_status['message'],
            'queue_id': queue_id,
            'resets_in_minutes': limit_status['resets_in_minutes']
        }
    
    # Proceed with job
    
except RateLimitExceeded as e:
    raise HTTPException(429, detail={
        'message': e.message,
        'resets_in_minutes': e.resets_in_minutes,
        'limit_type': e.limit_type
    })
```

### Checks Before Downloads

```python
# In _process_video method
try:
    download_status = rate_limiter.check_download_limits(
        user_id=user_id,
        count=len(videos_to_download),
        is_admin=is_admin
    )
    
    if download_status['queued']:
        # Handle admin queueing
        pass
    
except RateLimitExceeded as e:
    # Handle limit exceeded
    pass
```

---

## API Response Format

### Success (New Videos Found)

```json
{
  "status": "success",
  "message": "Found 8 new videos, downloading 3",
  "job_id": "abc-123-def",
  "data": {
    "requested": 3,
    "enumerated": 15,
    "new_found": 8,
    "duplicates_skipped": 7,
    "downloading": 3,
    "remaining_new": 5
  },
  "rate_limits": {
    "user_queries_remaining": 3,
    "user_downloads_remaining": 17,
    "url_queries_remaining": 2,
    "resets_in_minutes": 45
  }
}
```

### No New Videos

```json
{
  "status": "info",
  "message": "No new videos available (15 already downloaded)",
  "job_id": null,
  "data": {
    "requested": 3,
    "enumerated": 15,
    "new_found": 0,
    "duplicates_skipped": 15
  },
  "rate_limits": {
    "user_queries_remaining": 4,
    "user_downloads_remaining": 20,
    "resets_in_minutes": 23
  }
}
```

### Rate Limit Exceeded

```json
{
  "status": "error",
  "error": "rate_limit_exceeded",
  "message": "Rate limit exceeded: 5 queries per hour (resets in 23 minutes)",
  "rate_limits": {
    "user_queries_remaining": 0,
    "resets_in_minutes": 23,
    "limit_type": "user_query_hourly"
  }
}
```

### Admin Queued

```json
{
  "status": "queued",
  "message": "Request queued (rate limit: 5 queries/hour)",
  "queue_id": "xyz-789-abc",
  "position": 3,
  "rate_limits": {
    "resets_in_minutes": 23
  }
}
```

---

## Database Migration

### SQL Migration

```sql
-- Add rate_limits table
CREATE TABLE rate_limits (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(255),
    resource_type VARCHAR(50) NOT NULL,
    resource_key VARCHAR(255),
    count INTEGER NOT NULL DEFAULT 1,
    window_start TIMESTAMP NOT NULL,
    window_end TIMESTAMP NOT NULL,
    window_type VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_rate_limits_user ON rate_limits(user_id, resource_type, window_start);
CREATE INDEX ix_rate_limits_global ON rate_limits(resource_type, resource_key, window_start);

-- Add admin_queue table
CREATE TABLE admin_queue (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    request_type VARCHAR(50) NOT NULL,
    request_url TEXT NOT NULL,
    request_params TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    priority INTEGER DEFAULT 0,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    error_message TEXT,
    job_id VARCHAR(36) REFERENCES jobs(id),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_admin_queue_status ON admin_queue(status, created_at);
```

### Alembic Migration

```python
"""add_rate_limiting

Revision ID: add_rate_limiting_001
Revises: previous_revision
Create Date: 2025-11-13

"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    # Create rate_limits table
    op.create_table(
        'rate_limits',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(255), nullable=True),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_key', sa.String(255), nullable=True),
        sa.Column('count', sa.Integer, nullable=False, default=1),
        sa.Column('window_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('window_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('window_type', sa.String(20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False)
    )
    
    op.create_index('ix_rate_limits_user', 'rate_limits', ['user_id', 'resource_type', 'window_start'])
    op.create_index('ix_rate_limits_global', 'rate_limits', ['resource_type', 'resource_key', 'window_start'])
    
    # Create admin_queue table
    op.create_table(
        'admin_queue',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(255), nullable=False),
        sa.Column('request_type', sa.String(50), nullable=False),
        sa.Column('request_url', sa.Text, nullable=False),
        sa.Column('request_params', sa.Text, nullable=True),
        sa.Column('status', sa.String(20), nullable=False, default='pending'),
        sa.Column('priority', sa.Integer, default=0),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('job_id', sa.String(36), sa.ForeignKey('jobs.id'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False)
    )
    
    op.create_index('ix_admin_queue_status', 'admin_queue', ['status', 'created_at'])

def downgrade():
    op.drop_index('ix_admin_queue_status')
    op.drop_table('admin_queue')
    op.drop_index('ix_rate_limits_global')
    op.drop_index('ix_rate_limits_user')
    op.drop_table('rate_limits')
```

---

## Testing Plan

### 1. Smart Enumeration Tests

```python
# Test: Finds new videos from larger pool
- Create 10 videos in DB (user1)
- Query playlist with 15 videos, max_items=3
- Expected: Skip 10 duplicates, download 3 new (videos 11-13)

# Test: Respects max_items_limit
- Request max_items=50
- Expected: Capped at 10 (MAX_ITEMS_LIMIT)

# Test: Handles "no new videos"
- All enumerated videos already in DB
- Expected: Returns "No new videos available" message
```

### 2. Rate Limiting Tests

```python
# Test: Per-user hourly limit
- Make 5 queries (limit reached)
- 6th query fails with 429
- Wait 1 hour, retry succeeds

# Test: Per-URL hourly limit
- Query playlist A: 3 times (limit reached)
- Query playlist B: 3 times (succeeds - different URL)
- Query playlist A: fails with 429

# Test: Global limit protection
- Simulate 10 users × 20 queries each = 200 (limit reached)
- Next query fails with "Service busy"

# Test: Admin queueing
- Admin makes 6th query (exceeds limit)
- Expected: Request queued, returns queue_id
```

### 3. Integration Tests

```python
# Test: Complete flow
1. User queries playlist (5 videos total, 3 already downloaded)
2. Smart enumeration finds 2 new
3. Downloads 2 new videos
4. Returns stats: found=2, downloaded=2, remaining=0

# Test: Multi-user scenario
- User A: 5 queries (limit reached)
- User B: 5 queries (succeeds - different user)
- User A: fails with 429
```

---

## Deployment Checklist

- [ ] Run database migration (add tables + indexes)
- [ ] Restart api-downloader container
- [ ] Test smart enumeration (playlist with known videos)
- [ ] Test rate limiting (make 6 queries rapidly)
- [ ] Update frontend modal (show feedback)
- [ ] Monitor logs for rate limit hits
- [ ] Document for users (link to USER-RATE-LIMITS.md)

---

## Configuration Tuning

### Conservative (Current)

```properties
DEFAULT_MAX_ITEMS=3
MAX_ITEMS_LIMIT=10
ENUMERATION_MULTIPLIER=5
USER_MAX_QUERIES_PER_HOUR=5
GLOBAL_MAX_DOWNLOADS_PER_HOUR=40
```

### Aggressive (If needed)

```properties
DEFAULT_MAX_ITEMS=5
MAX_ITEMS_LIMIT=20
ENUMERATION_MULTIPLIER=10
USER_MAX_QUERIES_PER_HOUR=10
GLOBAL_MAX_DOWNLOADS_PER_HOUR=80
```

### Production (Multi-user VPS)

```properties
DEFAULT_MAX_ITEMS=3
MAX_ITEMS_LIMIT=5
ENUMERATION_MULTIPLIER=3
USER_MAX_QUERIES_PER_HOUR=3
GLOBAL_MAX_DOWNLOADS_PER_HOUR=30
```

---

## Next Actions

1. **Implement Smart Enumeration** in `ingest.py`
2. **Integrate Rate Limiting** in `ingest.py` and `routes/jobs.py`
3. **Run Database Migration**
4. **Update Frontend** (`KBBuildModal.tsx`)
5. **Test Complete Flow**
6. **Document User-Facing Changes**

Ready to proceed with implementation! 🚀
