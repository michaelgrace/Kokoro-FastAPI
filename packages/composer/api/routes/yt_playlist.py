"""API routes for YouTube playlist curation functionality."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func, and_, desc
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from ..db import get_session
from ..models import Video, KnowledgeBase, YtPlaylistSource, YtPlaylistItem, YtDownloadQuota
from ..config import yt_playlist_config

router = APIRouter(prefix="/yt-playlists", tags=["yt-playlists"])
config = yt_playlist_config


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class ChannelInfo(BaseModel):
    """Channel information for dropdown filter."""
    channel_id: str
    channel_name: str
    video_count: int
    last_updated: datetime | None
    update_available: bool  # True if last_updated > 14 days ago

class ChannelListResponse(BaseModel):
    """List of channels in a KB."""
    items: List[ChannelInfo]
    total: int

class QueueStatus(BaseModel):
    """Current queue status."""
    current_count: int
    max_size: int
    available_slots: int
    processing_status: str  # idle, processing
    next_process_time: datetime | None

class BatchQueueRequest(BaseModel):
    """Request to add multiple videos to queue."""
    video_ids: List[str] = Field(..., description="List of video IDs to queue")
    kb_id: str = Field(..., description="Knowledge Base ID")

class BatchQueueResponse(BaseModel):
    """Response after queuing videos."""
    queued_count: int
    skipped_count: int
    skipped_reasons: dict  # video_id -> reason
    queue_status: QueueStatus


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("/channels", response_model=ChannelListResponse)
def list_channels(
    kb_id: str = Query(..., description="Knowledge Base ID"),
    db: Session = Depends(get_session)
):
    """
    Get list of unique channels in a Knowledge Base with video counts and update status.
    
    Used for channel filter dropdown (YouTube type only).
    Shows last update time and whether update is available (>14 days).
    """
    # Verify KB exists
    kb = db.get(KnowledgeBase, kb_id)
    if not kb:
        raise HTTPException(404, f"Knowledge Base '{kb_id}' not found")
    
    # Get unique channels with counts from videos in this KB
    from ..models import KBVideo
    query = (
        select(
            Video.channel_id,
            Video.channel_name,
            func.count(Video.video_id).label('video_count')
        )
        .join(KBVideo, Video.video_id == KBVideo.video_id)
        .where(
            and_(
                KBVideo.kb_id == kb_id,
                Video.channel_id.isnot(None)  # Has channel_id = YouTube video
            )
        )
        .group_by(Video.channel_id, Video.channel_name)
        .order_by(desc('video_count'))
    )
    
    results = db.execute(query).all()
    
    # Get last update times from yt_playlist_sources
    cooldown_days = config.update_channel_cooldown_days
    from datetime import timezone
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=cooldown_days)
    
    channels = []
    for channel_id, channel_name, video_count in results:
        # Find last refresh for this channel in this KB
        source = db.execute(
            select(YtPlaylistSource)
            .where(
                and_(
                    YtPlaylistSource.channel_id == channel_id,
                    YtPlaylistSource.kb_id == kb_id
                )
            )
        ).scalar_one_or_none()
        
        last_updated = source.last_refreshed_at if source else None
        update_available = last_updated is None or last_updated < cutoff_date
        
        channels.append(ChannelInfo(
            channel_id=channel_id,
            channel_name=channel_name or 'Unknown',
            video_count=video_count,
            last_updated=last_updated,
            update_available=update_available
        ))
    
    return ChannelListResponse(
        items=channels,
        total=len(channels)
    )


@router.get("/queue-status", response_model=QueueStatus)
def get_queue_status(
    kb_id: str | None = Query(None, description="Optional KB ID to filter queue"),
    db: Session = Depends(get_session)
):
    """
    Get current queue status: count, capacity, available slots.
    
    Optionally filter by KB ID.
    """
    # Count queued items
    query = select(func.count()).select_from(YtPlaylistItem).where(
        YtPlaylistItem.status == 'queued'
    )
    
    if kb_id:
        # Filter by KB through playlist_source
        query = query.join(
            YtPlaylistSource,
            YtPlaylistItem.playlist_source_id == YtPlaylistSource.id
        ).where(YtPlaylistSource.kb_id == kb_id)
    
    current_count = db.scalar(query) or 0
    max_size = config.max_queue_size
    available_slots = max_size - current_count
    
    # TODO: Determine processing status (requires background worker integration)
    processing_status = "idle"
    next_process_time = None  # TODO: Calculate based on last process + interval
    
    return QueueStatus(
        current_count=current_count,
        max_size=max_size,
        available_slots=available_slots,
        processing_status=processing_status,
        next_process_time=next_process_time
    )


@router.post("/batch-queue", response_model=BatchQueueResponse)
def batch_queue_videos(
    request: BatchQueueRequest,
    db: Session = Depends(get_session)
):
    """
    Add multiple videos to the processing queue.
    
    Validates:
    - Queue capacity (max 20)
    - Videos exist
    - Videos not already in KB
    - Videos not already queued
    
    Returns count of queued vs skipped with reasons.
    """
    # Verify KB exists
    kb = db.get(KnowledgeBase, request.kb_id)
    if not kb:
        raise HTTPException(404, f"Knowledge Base '{request.kb_id}' not found")
    
    # Check current queue status
    queue_status = get_queue_status(kb_id=request.kb_id, db=db)
    
    if queue_status.available_slots == 0:
        raise HTTPException(400, "Queue is full (20/20). Process existing queue first.")
    
    # Validate each video
    queued_count = 0
    skipped_count = 0
    skipped_reasons = {}
    
    for video_id in request.video_ids[:queue_status.available_slots]:  # Limit to available slots
        # Check if video exists
        video = db.get(Video, video_id)
        if not video:
            skipped_count += 1
            skipped_reasons[video_id] = "Video not found"
            continue
        
        # Check if already in KB
        from ..models import KBVideo
        in_kb = db.execute(
            select(KBVideo).where(
                and_(
                    KBVideo.kb_id == request.kb_id,
                    KBVideo.video_id == video_id
                )
            )
        ).scalar_one_or_none()
        
        if in_kb:
            skipped_count += 1
            skipped_reasons[video_id] = "Already in KB"
            continue
        
        # Check if already queued
        playlist_item = db.execute(
            select(YtPlaylistItem).where(
                and_(
                    YtPlaylistItem.video_id == video_id,
                    YtPlaylistItem.status == 'queued'
                )
            )
        ).scalar_one_or_none()
        
        if playlist_item:
            skipped_count += 1
            skipped_reasons[video_id] = "Already queued"
            continue
        
        # Get or create playlist source
        source = db.execute(
            select(YtPlaylistSource).where(
                and_(
                    YtPlaylistSource.kb_id == request.kb_id,
                    YtPlaylistSource.channel_id == video.channel_id
                )
            )
        ).scalar_one_or_none()
        
        if not source:
            # Create new source
            source = YtPlaylistSource(
                source_url=f"https://youtube.com/channel/{video.channel_id}",
                source_type='channel',
                channel_id=video.channel_id,
                channel_name=video.channel_name,
                kb_id=request.kb_id,
                total_videos=0,
                created_at=datetime.utcnow()
            )
            db.add(source)
            db.flush()
        
        # Create or update playlist item
        if not playlist_item:
            # Get next queue position
            max_position = db.scalar(
                select(func.max(YtPlaylistItem.queue_position))
                .where(YtPlaylistItem.status == 'queued')
            ) or 0
            
            playlist_item = YtPlaylistItem(
                playlist_source_id=source.id,
                video_id=video_id,
                title=video.title,
                duration_seconds=video.duration_seconds,
                status='queued',
                queue_position=max_position + 1,
                queue_status='pending',
                queued_at=datetime.utcnow(),
                discovered_at=datetime.utcnow(),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(playlist_item)
        
        queued_count += 1
    
    # Handle videos beyond available slots
    if len(request.video_ids) > queue_status.available_slots:
        excess_count = len(request.video_ids) - queue_status.available_slots
        for video_id in request.video_ids[queue_status.available_slots:]:
            skipped_count += 1
            skipped_reasons[video_id] = "Queue full"
    
    db.commit()
    
    # Get updated queue status
    updated_status = get_queue_status(kb_id=request.kb_id, db=db)
    
    return BatchQueueResponse(
        queued_count=queued_count,
        skipped_count=skipped_count,
        skipped_reasons=skipped_reasons,
        queue_status=updated_status
    )


@router.post("/batch-reject")
def batch_reject_videos(
    video_ids: List[str] = Query(..., description="Video IDs to reject"),
    reason: str = Query("User rejected", description="Rejection reason"),
    db: Session = Depends(get_session)
):
    """
    Reject multiple videos (soft delete).
    
    Sets status='rejected', adds timestamp and reason.
    Can be re-enabled later by user.
    """
    rejected_count = 0
    
    for video_id in video_ids:
        playlist_item = db.execute(
            select(YtPlaylistItem).where(
                and_(
                    YtPlaylistItem.video_id == video_id,
                    YtPlaylistItem.status != 'in_kb'  # Can't reject items already in KB
                )
            )
        ).scalar_one_or_none()
        
        if playlist_item:
            playlist_item.status = 'rejected'
            playlist_item.rejected_at = datetime.utcnow()
            playlist_item.rejected_reason = reason
            playlist_item.updated_at = datetime.utcnow()
            rejected_count += 1
    
    db.commit()
    
    return {"rejected_count": rejected_count}


@router.post("/re-enable")
def re_enable_videos(
    video_ids: List[str] = Query(..., description="Video IDs to re-enable"),
    db: Session = Depends(get_session)
):
    """
    Re-enable previously rejected videos.
    
    Sets status back to 'discovered' and clears rejection metadata.
    """
    re_enabled_count = 0
    
    for video_id in video_ids:
        playlist_item = db.execute(
            select(YtPlaylistItem).where(
                and_(
                    YtPlaylistItem.video_id == video_id,
                    YtPlaylistItem.status == 'rejected'
                )
            )
        ).scalar_one_or_none()
        
        if playlist_item:
            playlist_item.status = 'discovered'
            playlist_item.rejected_at = None
            playlist_item.rejected_reason = None
            playlist_item.updated_at = datetime.utcnow()
            re_enabled_count += 1
    
    db.commit()
    
    return {"re_enabled_count": re_enabled_count}
