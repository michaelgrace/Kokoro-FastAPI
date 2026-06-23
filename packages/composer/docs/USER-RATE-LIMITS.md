# Rate Limiting & Fair Use Policy

**Last Updated**: November 13, 2025

## Overview

To ensure service reliability and comply with YouTube's terms of service, we implement fair use rate limiting for all users. These limits protect our service from being flagged or throttled by YouTube while ensuring equitable resource distribution.

---

## Rate Limits

### Per User Limits
**Prevents individual abuse**

| Resource | Hourly Limit | Daily Limit | Cooldown |
|----------|--------------|-------------|----------|
| Playlist/Channel Queries | 5 | - | 1 hour |
| Video Downloads | 20 | 50 | 1 hour / 24 hours |

### Per URL Limits
**Prevents hammering same playlist/channel**

| Resource | Hourly Limit | Daily Limit | Cooldown |
|----------|--------------|-------------|----------|
| Same Playlist/Channel | 3 queries | 10 queries | 1 hour / 24 hours |

### Global Limits
**Protects service IP from YouTube throttling**

| Resource | Hourly Limit | Notes |
|----------|--------------|-------|
| Metadata Queries | 200 | Across all users |
| Video Downloads | 40 | Across all users |
| Transcript Fetches | 100 | Across all users |

---

## Smart Enumeration

When you request videos from a playlist or channel, our system uses **smart enumeration** to find new content efficiently:

### How It Works

1. **Request**: You ask for 3 new videos from a playlist
2. **Enumeration**: System scans 15 videos (3 × multiplier of 5)
3. **Filtering**: Removes videos you've already downloaded
4. **Selection**: Takes first 3 new videos
5. **Feedback**: Shows "Found 8 new, downloading 3"

### Benefits

- ✅ **Always gets new videos** - Skips duplicates automatically
- ✅ **No wasted queries** - One request gets your next batch
- ✅ **Clear feedback** - Shows how many new videos available
- ✅ **Efficient** - Lightweight metadata scanning (not heavy downloads)

### Example Scenario

```
Your Curated Playlist: 50 videos, growing weekly

Week 1: Query → Found 50 new, downloaded 3 (videos 1-3) ✅
Week 2: Query → Found 47 new, downloaded 3 (videos 4-6) ✅
Week 3: Query → Found 44 new, downloaded 3 (videos 7-9) ✅
...
Week 17: Query → Found 2 new, downloaded 2 (videos 49-50) ⚠️
Week 18: Query → No new videos available 🛑
```

---

## Configuration

### Default Settings

```properties
DEFAULT_MAX_ITEMS=3              # Conservative default
MAX_ITEMS_LIMIT=10               # Hard limit per query
ENUMERATION_MULTIPLIER=5         # Scan 5× your request
MAX_ENUMERATION_ABSOLUTE=100     # Never scan more than 100
```

### UI Controls

In the upload modal, you can adjust:

- **Max Items**: 3-10 videos per query
- **Default**: 3 (recommended for testing)
- **Max**: 10 (for batch imports)

---

## Rate Limit Responses

### Success Response

```json
{
  "status": "success",
  "message": "Found 8 new videos, downloading 3",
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
    "resets_in_minutes": 45
  }
}
```

### No New Videos

```json
{
  "status": "info",
  "message": "No new videos available (15 already downloaded)",
  "data": {
    "requested": 3,
    "enumerated": 15,
    "new_found": 0,
    "duplicates_skipped": 15
  }
}
```

### Rate Limit Exceeded

```json
{
  "status": "error",
  "message": "Rate limit exceeded: 5 queries per hour (resets in 23 minutes)",
  "rate_limits": {
    "user_queries_remaining": 0,
    "user_downloads_remaining": 15,
    "resets_in_minutes": 23
  }
}
```

---

## Tips for Efficient Usage

### ✅ Best Practices

1. **Use max_items=3 for testing** - Quick iterations without burning limits
2. **Use max_items=10 for batch imports** - One-time content ingestion
3. **Wait 15-30 minutes between large queries** - Let limits reset
4. **Different playlists don't share limits** - Diversify your sources
5. **Check rate limit feedback** - Plan your next query timing

### ❌ Anti-Patterns

1. **Don't spam same playlist** - Will hit per-URL limit
2. **Don't use max_items=10 repeatedly** - Burns hourly limit fast
3. **Don't query when limit shows 0** - Wait for reset

### 📊 Usage Scenarios

**Light Usage** (Single creator)
- 5 queries/hour = ~15 videos/hour
- Perfect for daily content curation
- Never hits limits

**Moderate Usage** (Multiple playlists)
- Spread queries across different URLs
- Each URL: 3 queries/hour
- 5-10 URLs = plenty of capacity

**Heavy Usage** (Batch import)
- Day 1: Import 50 videos (5 queries × 10 videos)
- Wait 1 hour for reset
- Day 1 continued: Import another 40 videos
- Respect daily limit: 50 videos/day

---

## Why These Limits?

### YouTube's Perspective

YouTube tracks:
- API quota usage (metadata queries)
- Bandwidth usage (video downloads)
- Request patterns (anti-abuse)

Our limits keep us in the "safe zone":
- **Metadata queries**: 200/hour is ~5% of YouTube's soft limit
- **Video downloads**: 40/hour is well below throttling threshold
- **Pattern**: Distributed across users = organic traffic

### Multi-User Impact

With 10 simultaneous users:
- 10 users × 5 queries = 50 queries/hour ✅ Safe
- 10 users × 10 videos = 100 videos/hour ⚠️ Approaching limit
- Global caps prevent service-wide throttling

### Your Protection

- **Prevents service downtime** - YouTube won't flag/ban our IP
- **Fair resource distribution** - No single user monopolizes capacity
- **Predictable performance** - Service stays fast for everyone

---

## Admin Privileges

### Admin Bypass (Queueing)

Admins with `ADMIN_BYPASS_RATE_LIMITS=true` can:

- ✅ Exceed rate limits without blocking
- ✅ Requests automatically queued for processing
- ✅ High-priority queue for urgent needs
- ✅ View queue status in admin dashboard

### Admin Response (Rate Limited)

```json
{
  "status": "queued",
  "message": "Request queued (rate limit: 5 queries/hour)",
  "queue_id": "abc-123-def-456",
  "position": 3,
  "estimated_wait_minutes": 12,
  "rate_limits": {
    "resets_in_minutes": 23
  }
}
```

---

## Monitoring & Cleanup

### Automatic Cleanup

- Rate limit records auto-deleted after 7 days
- Queue items archived after completion
- Performance metrics tracked for optimization

### Health Checks

System monitors:
- Current usage vs limits
- Queue length (admin requests)
- Global throttling risk

---

## FAQ

### Q: What counts against my limits?

**Queries**: Each playlist/channel enumeration request
**Downloads**: Each video processed (transcript + enhancement)
**Transcripts**: Each YouTube subtitle fetch

### Q: Can I increase my limits?

For now, limits are global. Future updates may include:
- User tiers (free/pro)
- Custom limits per account
- Burst capacity for occasional heavy use

### Q: What happens if I hit a limit?

**Regular users**: Request blocked, clear message with reset time
**Admin users**: Request queued, processed when capacity available

### Q: Do failed requests count against limits?

**No** - Only successful operations increment counters. If a request fails (invalid URL, video unavailable), it doesn't consume your quota.

### Q: How do I check my current usage?

Every API response includes `rate_limits` object showing:
- Remaining queries/downloads
- Reset time in minutes
- Current window usage

---

## Technical Details

### Storage

Rate limits stored in PostgreSQL:
- Per-user tracking (future: auth integration)
- Per-URL tracking (prevents hammering)
- Global tracking (service protection)
- Rolling windows (hourly/daily)

### Cleanup

Automatic cleanup runs daily:
- Deletes records older than 7 days
- Archives completed queue items
- Optimizes database indexes

### Queue Processing

Admin queue processor:
- Runs every 5 minutes
- Processes highest priority first
- Respects rate limits for actual execution
- Updates status and error messages

---

## Support

Questions about rate limits? Contact admin or check:
- Current usage: API response `rate_limits` field
- Reset times: Shown in error messages
- Service status: Admin dashboard

---

**Remember**: These limits ensure reliable, sustainable service for everyone. Plan your queries strategically and you'll never hit them! 🚀
