# YouTube Playlist Curation System - Master Documentation

**Created**: November 15, 2025  
**Status**: Implementation in progress  
**Purpose**: SAAS-safe YouTube video curation with fail-fast transcript downloads and queue management

---

## Problem Statement

### The Achilles Heel
Current downloader workflow downloads entire channels immediately in burst traffic, creating **IP ban risk** from YouTube. With 5-6 beta testers building knowledge bases, we could exhaust daily request limits rapidly.

### User Insight
> "Most people will probably want to use YouTube, so I need to optimize and rate limit for this scenario"

### Critical Realizations
1. **Enumeration is cheap**: `--flat-playlist` = 1 request for entire channel (10 to 10,000 videos)
2. **Checking transcripts is expensive**: 1 request per video
3. **Users reject 40-60% of videos**: Checking rejected videos wastes requests
4. **Optimal strategy**: Enumerate → Curate → Check only selected videos

---

## Solution Architecture

### Three-Phase Strategy

```
Phase 1: ENUMERATE (1 request)
├─ Get up to 50 videos (configurable) from channel/playlist
├─ Extract: title, duration, upload_date, thumbnail
└─ Store in yt_playlist_items table with status='discovered'

Phase 2: CURATE (0 requests)
├─ User reviews list based on title/duration/date
├─ Rejects unwanted videos (status='rejected')
└─ Selects videos for processing (status='queued')

Phase 3: PROCESS (N requests, fail-fast)
├─ For each queued video:
│   ├─ Try download transcript (1 request)
│   │   ├─ Success → Upload to RAGFlow (transcript_status='downloaded')
│   │   └─ Fail → Mark unavailable (transcript_status='unavailable')
│   └─ If user still wants it → Download video for Whisper (1 request)
└─ Result: Average 1.1 requests/video vs 2.4 in old approach
```

### Request Math

| Scenario | Old Approach | New Approach | Savings |
|----------|-------------|--------------|---------|
| Transcript exists (90%) | 2 requests | 1 request | 50% |
| No transcript (10%) | 4 requests | 2 requests | 50% |
| **Average per video** | **2.4 requests** | **1.1 requests** | **54%** |
| **50 videos processed** | **120 requests** | **55 requests** | **54%** |

### Fail-Fast Transcript Logic

**Key Innovation**: Don't check if transcript exists, just try to download it.

```
Try download transcript (1 request)
├─ Success → Done! (1 request total)
└─ Fail → Mark as unavailable, show in UI (1 request total)

If user still wants it:
└─ Download video for Whisper (1 request) = 2 requests total worst-case
```

**Why This Works**:
- 80-90% of videos have transcripts
- Eliminates "check availability" request
- Natural error handling becomes the check
- UI shows "No Transcript" badge with "Download Video Instead" button

---

## Queue Management System

### The Buffer Strategy

**User Workflow**:
1. Queue 20 videos at once (max configurable)
2. System processes 5/day automatically (configurable)
3. When queue drops to 12, user can add 8 more
4. When queue drops to 5, user can add 15 more
5. **No babysitting required**

### Configuration
**File**: `packages/downloader/config/yt_playlist_settings.json`

```json
{
  "quota": {
    "daily_download_limit": 5,
    "max_queue_size": 20,
    "allow_queue_topping": true,
    "default_enumeration_limit": 50
  }
}
```

### Queue Status Display

```
UI shows:
├─ Current queue: 12/20 processing
├─ Available slots: 8
└─ Daily progress: 3/5 completed today

User can:
├─ Add 8 more videos (fills to 20/20)
└─ See estimated completion: 4 days remaining
```

---

## Database Schema

### Tables (V2 - Final)

**`yt_playlist_sources`** (renamed from curator_lists)
- Represents a YouTube channel or playlist being monitored
- Links to knowledge_bases via `kb_id`
- Auto-refresh configuration per source

**`yt_playlist_items`** (renamed from curator_list_items)
- Individual videos in a playlist
- Status tracking: discovered → queued → processing → in_kb
- Fail-fast transcript tracking: transcript_status, transcript_attempt_failed
- Queue management: queue_position, queue_status, queued_at
- Soft delete: rejected_at, rejected_reason

**`yt_download_quota`** (renamed from daily_download_quota)
- Daily limits per user
- Tracks videos_downloaded and videos_queued separately

### Key Columns

**Transcript Tracking** (fail-fast logic):
- `transcript_status`: pending | available | unavailable | downloaded
- `transcript_attempt_failed`: boolean
- `video_download_fallback`: boolean

**Queue Management**:
- `queue_position`: integer (1-20)
- `queue_status`: pending | processing | completed | failed
- `queued_at`: timestamp

**Status Tracking**:
- `status`: discovered | queued | processing | in_kb | rejected | failed
- `in_kb`: boolean (quick filter)

---

## Import Strategies (UX Optimization)

### Strategy Selection

**Quick Start** (≤10 videos):
- Enumerate + check transcripts immediately
- Fast feedback for small channels

**Balanced** (≤50 videos):
- Enumerate → user curates → check transcripts
- Default for most channels

**Full Archive** (all videos):
- Enumerate → always curate first
- For QuantumLabsChannel (87 videos)

**Date Range**:
- Enumerate → filter by date → curate
- Client-side filtering

### Check for Updates Feature

**Problem**: YouTube doesn't support date filtering in API  
**Solution**: Videos returned newest-first

**Strategy**: Check first 20 videos to catch 2-3 weeks of new uploads

---

## Code Structure

### Models
**File**: `api/models/yt_playlist.py`
- `YtPlaylistSource` - Channel/playlist being monitored
- `YtPlaylistItem` - Individual video with all status tracking
- `YtDownloadQuota` - Daily limits

### Services
**File**: `api/services/yt_playlist.py` (needs updating)
- `enumerate_source()` - Phase 1 enumeration
- `process_video_for_kb()` - Fail-fast transcript download
- `check_queue_capacity()` - Queue management
- `add_to_queue()` - With slot validation

### Routes
**File**: `api/routes/yt_playlist.py` (needs renaming)
- `POST /yt-playlists/enumerate` - Import channel/playlist
- `GET /yt-playlists/{id}` - Get source with items
- `POST /yt-playlists/{id}/queue-selected` - Add to queue
- `GET /yt-playlists/queue/status` - Current queue state
- `POST /yt-playlists/{item_id}/download-video` - Fallback for no transcript

### Configuration
**File**: `config/yt_playlist_settings.json`
**Loader**: `api/config/yt_playlist_config.py` (singleton with hot-reload)

### Migration
**File**: `api/migrations/versions/0007_yt_playlist_curation_v2.py`
**Status**: ✅ Applied successfully

---

## UI Requirements (Content Library Enhanced)

### Filter Bar
```
Filters: [Newest First ▼] [All Types ▼] [All Channels ▼ - disabled until YouTube selected]

When YouTube selected:
Filters: [Newest First ▼] [YouTube ▼] [All Channels ▼ - now enabled]        Queue: 12/20    [🌙 Dark Mode]
```

### Channel Dropdown (YouTube Only)
```
[All Channels ▼]
├─ All Channels (50 videos)
├─ QuantumLabsChannel (25 videos) - Tooltip: "Last updated 16d ago. Update available."
└─ AI Github (25 videos) - Tooltip: "Last updated 3d ago. Available in 11d."
```

### Status Badges (Color-Coded, YouTube Only)
- 🟢 **In KB** (green) - Successfully in RAGFlow, cannot queue again
- 🟡 **Queued** (yellow) - Position in queue shown in list
- � **Failed** (red) - Download failed, tooltip shows reason + "Try Again" button
- 🚫 **Rejected** (gray) - User rejected, can re-enable
- ⚪ **Discovered** (light gray) - Found but not actioned yet

### Batch Selection (Gmail-style)
```
☐ Select All (25 videos)

☐ Video A - Discovered - 10:23
☐ Video B - Discovered - 15:45
☐ Video C - Failed - 8:12 [Try Again]
☐ Video D - Discovered - 12:34

[Add 4 to Queue (16 slots available)] [Reject Selected]
```

### Update Channel Button
**Appears when**: Specific channel selected (not "All Channels")

**Enabled when**:
- Last update ≥14 days ago
- Queue not full (< 20/20)
- Daily enumeration limit not exceeded (< 10/10)

**Disabled tooltip examples**:
- "Last updated 3 days ago. Available in 11 days"
- "Queue full (20/20). Process queue first"
- "Daily limit reached (10/10 channel updates). Try tomorrow"

**Enabled tooltip**: "Check for 10 newest videos (1 YT request)"

### Import Modal

**Strategy Selection**:
- Radio buttons: Quick Start | Balanced | Full Archive | Date Range
- Shows estimated video count after enumeration
- Warning if >20 videos selected without curation

---

## SAAS Scalability

### Beta Testing Math

**Assumptions**:
- 5-6 beta testers
- Each imports 1-2 channels (50-100 videos each)
- Daily quota: 5 videos/user = 30 videos/day total

**Request Budget**:
- Enumeration: 6 users × 2 channels = 12 requests (one-time)
- Processing: 30 videos/day × 1.1 avg requests = 33 requests/day
- **Total first day**: 45 requests
- **Subsequent days**: 33 requests/day

**Sustainability**: ✅ Well within YouTube API limits

### Production Scaling

**When to increase limits**:
- More than 10 active users
- Users importing 100+ video channels regularly
- Multiple KB builds per day

**Scaling levers**:
1. Increase `daily_download_limit` in config
2. Implement user-tier system (free vs paid)
3. Add CDN caching for thumbnail/metadata
4. Batch processing optimization (already designed)

---

## Implementation Status

### ✅ Completed
- [x] Database migration 0007 applied
- [x] New schema with fail-fast columns
- [x] JSON config system created
- [x] Queue management design
- [x] Python models updated (yt_playlist.py)

### ⏳ In Progress
- [ ] Update services for fail-fast logic
- [ ] Update routes to /yt-playlists/*
- [ ] Implement queue management endpoints
- [ ] Build frontend UI

### 📋 Testing Plan
1. Import QuantumLabsChannel (87 videos) - verify 1 request
2. Curate to select 20 videos
3. Queue all 20 - verify queue status
4. Process 5 with fail-fast - verify transcript status
5. Top up queue to 20 again - verify slot validation
6. Verify daily worker processes remaining videos

---

## Business Rules

### Immutable Constraints
1. **Max queue size**: 20 (admin configurable)
2. **Daily limit**: 5 videos/day (admin configurable)
3. **Enumeration limit**: 50 videos default (admin configurable)
4. **Fail-fast**: Always try transcript first (not configurable - core optimization)

### User Controls
1. **Queue topping**: Enabled by default
2. **Auto-refresh**: Enabled by default (7 day interval)
3. **Import strategy**: User selects per-import
4. **Rejection**: Soft delete (can undo)

### Admin Controls
All settings in `config/yt_playlist_settings.json`:
- Rate limiting delays
- Quota limits
- UI defaults
- Processing retries
- Notification preferences (future)

---

## Success Metrics

### Request Efficiency
- **Target**: <2 requests per video processed
- **Current**: 1.1 requests per video (54% savings)

### User Experience
- **Target**: Queue 20 videos in <30 seconds
- **Target**: Process 1 video in <10 seconds (if transcript available)

### System Health
- **Target**: 0 IP bans from YouTube
- **Target**: 95% transcript success rate
- **Target**: <5% user-requested video fallbacks

---

## Future Enhancements (Not MVP)

1. **Smart scheduling**: Process videos during off-peak hours
2. **Channel templates**: Save import preferences per channel
3. **Bulk operations**: Select all, reject all, queue all
4. **Email notifications**: Queue complete, new uploads detected
5. **Analytics**: Request usage per KB, per user, per channel
6. **Video preview**: Inline player before queuing
7. **Transcript preview**: Show transcript excerpt before download

---

## Related Files

### Configuration
- `config/yt_playlist_settings.json` - All admin settings
- `api/config/yt_playlist_config.py` - Config loader

### Database
- `api/migrations/versions/0007_yt_playlist_curation_v2.py` - Schema migration
- `api/models/yt_playlist.py` - SQLAlchemy models

### Backend
- `api/services/yt_playlist.py` - Business logic (needs updating)
- `api/routes/yt_playlist.py` - API endpoints (needs renaming)

### Testing
- `test_curator_api.py` - End-to-end test suite (needs updating)

---

**Last Updated**: November 15, 2025  
**Next Steps**: Update services and routes, then test with QuantumLabsChannel
