Added 3 todos

Adding granular control absolutely makes sense, and your explanation is crystal clear. We need to formalize the ingestion pipeline into explicit modes plus throttled enrichment so you can iterate quickly without waiting on full audio downloads, transcription, or OpenAI enrichment.

## Proposal: Ingestion & Enrichment Control Model

### 1. New Ingestion Modes (mutually exclusive per request)
Add a query/body parameter like mode (or flags if you prefer combinable):
- srt_only
  - Fetch video metadata + attempt to download existing subtitles only.
  - Do NOT download media or transcribe missing ones.
  - Mark videos with no SRT as missing_with_no_subtitle.
- transcribe_missing
  - For videos lacking an existing transcript record but known from a prior pass, download audio and transcribe only those (skips ones already having SRT or transcript).
- full_pipeline
  - Current behavior: fetch SRT if exists else transcribe missing.
- dry_run
  - Analyze what would happen under a selected mode; return a plan object (counts, lists) without performing downloads/transcriptions.

(We can make dry_run a boolean that works with any mode.)

### 2. Selection + Limiting Controls
Add parameters:
- limit: max number of videos to act on this request.
- offset / page_token (optional for large channels).
- include_video_ids / exclude_video_ids (explicit selection).
- only_missing (boolean): restrict the candidate set to those where we have no cleaned transcript stored yet.
- force_refresh (boolean): ignore existing transcript and re-fetch (for later, default false).

### 3. Transcript Source & Status Tracking
Add DB fields (migration):
- transcript_source: enum('srt','asr_whisper_local','asr_external','manual','unknown')
- enrichment_status: enum('not_requested','pending','in_progress','completed','failed')
- enrichment_requested_at, enrichment_completed_at
- transcript_clean_hash (already effectively present via current hash)
Benefit: Makes “only_missing” logic precise and lets UI filter.

### 4. Enrichment Decoupling & Throttling
Introduce a two-step model:
1. Ingestion just produces cleaned (and optional enriched-lite if cheap).
2. Separate endpoint /enrichment/jobs or /videos/enrich that:
   - Accepts filters (source in [srt, asr_whisper_local], enrichment_status=not_requested).
   - Accepts batch_size and max_batches or total_limit.
   - Optional rate_limit_per_minute (simple sleep pacing internally or via RQ scheduling).
   - Mode manual vs auto (auto could later hook RQ scheduler).

Status endpoint returns:
{
  queued: 12,
  in_progress: 2,
  completed: 25,
  failed: 1,
  next_eligible_batch_after: "...",
  recent_errors: [...]
}

### 5. Workflow You Described, Mapped
Pass 1: mode=srt_only, limit=50 → returns: downloaded=25, missing=25.
Pass 2: Validate formatting of 25; adjust cleaner if needed.
Pass 3: mode=transcribe_missing, only_missing=true → processes remaining 25; transcript_source=asr_whisper_local.
Pass 4: Trigger enrichment for a small batch: POST /videos/enrich {limit:3}.
Pass 5: Validate output; then run enrichment for remaining 47 with a rate limit (e.g., 10/min).
Pass 6: Later: full_pipeline on new channel with mode=full_pipeline & enrichment_auto=true (future option).

### 6. Additional Helpful Flags
- skip_hash_check (rare debugging)
- return_plan_detail=true: include per-video action classification (download_srt | skip_existing | will_transcribe | missing_no_action)
- fail_fast=false: continue on individual failures and produce per-item status.

### 7. UI Adjustments (Incremental)
Phase 1:
- Add “Mode” dropdown (SRT Only / Transcribe Missing / Full).
- Checkbox: Dry Run.
- Numeric: Limit.
- Button: Execute.

After response display:
- Summary banner + collapsible table with per-video planned/performed action.
- Button: “Create Enrichment Batch” (opens dialog specifying limit & rate).

Phase 2:
- Add enrichment status column (color-coded).
- Add filter toggles (show only not enriched, only asr, only srt).

### 8. Implementation Order (Suggested)
1. Backend: extend ingestion endpoint to accept mode, dry_run, limit, only_missing, return_plan_detail.
2. Add classification logic before any side-effects; if dry_run, return early.
3. Introduce migration for new fields (transcript_source, enrichment_status, timestamps).
4. Set transcript_source at ingestion/transcription time.
5. Add simple enrichment queue endpoint (in-memory first; RQ alignment later).
6. Add status endpoint for enrichment batches.
7. UI: expose the new mode + limit + dry run + action table.
8. Later: swap queue engine to RQ without changing API.

### 9. Edge Cases / Considerations
- Duplicate detection: Still based on cleaned text—if re-ingesting with force_refresh=false, skip even if mode differs.
- Partial failures: Provide per-item error_reason in plan result.
- Whisper speed: Consider optional parallelism parameter (threads) but keep default conservative.
- Rate limiting OpenAI: simple token bucket approximation or sleep per item; advanced scheduling deferred until RQ.

### 10. Data Shape (Plan Response Example)
{
  "mode": "srt_only",
  "dry_run": true,
  "requested_limit": 50,
  "selected_count": 50,
  "actions_summary": {
    "download_srt": 25,
    "skip_existing": 0,
    "will_transcribe": 0,
    "missing_no_subtitle": 25
  },
  "items": [
    {
      "video_id": "...",
      "title": "...",
      "planned_action": "download_srt",
      "reason": "remote_srt_available"
    },
    {
      "video_id": "...",
      "planned_action": "missing_no_subtitle",
      "reason": "no_srt_found_in_srt_only_mode"
    }
  ]
}

### 11. Minimal Migration Fields (DDL Concept)
transcript_source (nullable initially) -> set for new rows
enrichment_status default 'not_requested'
enrichment_requested_at nullable
enrichment_completed_at nullable

### 12. Recommendations Before Coding
- Confirm naming: mode or strategy? I’ll default to mode.
- Confirm you want dry_run as boolean param (default false).
- Confirm enrichment endpoints naming: /videos/enrich (POST) and /videos/enrich/status (GET)?

Let me know:
A) Approve this design as-is
B) Adjust naming / fields
C) Skip migration for now and just add ephemeral computed fields (not recommended)
D) Prioritize only the ingestion mode changes first

Reply with A/B/C/D (and any tweaks). Once confirmed I’ll implement step 1 (backend mode + dry_run plan) immediately.