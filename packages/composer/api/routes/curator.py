"""API routes for curator functionality."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_session
from api.services.curator import CuratorService
from api.models.curator import CuratorList, CuratorListItem


router = APIRouter(prefix="/curator", tags=["curator"])


# Request/Response Models
class EnumerateRequest(BaseModel):
    """Request to enumerate playlist/channel."""
    source_url: str = Field(..., description="YouTube channel or playlist URL")
    max_videos: Optional[int] = Field(None, description="Optional limit on videos to enumerate")


class CuratorListResponse(BaseModel):
    """Response with curator list details."""
    id: int
    source_url: str
    source_type: str
    channel_name: Optional[str]
    playlist_name: Optional[str]
    total_videos: int
    already_downloaded: int
    has_transcript: int
    no_transcript: int
    not_checked: int
    user_selected: int
    queued: int
    manual_transcripts_count: int
    auto_transcripts_count: int
    available_for_download: int
    last_refreshed_at: Optional[str]
    created_at: str


class VideoItemResponse(BaseModel):
    """Individual video in curator list."""
    id: int
    video_id: str
    title: Optional[str]
    duration_seconds: Optional[int]
    upload_date: Optional[str]
    position_in_list: Optional[int]
    already_downloaded: bool
    has_transcript: Optional[bool]
    transcript_type: Optional[str]
    user_selected: bool
    user_excluded: bool
    queued_for_download: bool
    error_message: Optional[str]


class CuratorListWithItemsResponse(BaseModel):
    """Full curator list with all items."""
    summary: CuratorListResponse
    items: List[VideoItemResponse]


class CheckTranscriptsRequest(BaseModel):
    """Request to check transcript availability."""
    video_ids: Optional[List[str]] = Field(None, description="Specific video IDs to check (None = check all)")
    rate_limit_delay: float = Field(1.5, description="Delay between checks in seconds")


class QueueVideosRequest(BaseModel):
    """Request to queue videos for download."""
    video_ids: List[str] = Field(..., description="Video IDs to queue")
    user_id: Optional[str] = Field(None, description="User ID for quota tracking")
    spread_hours: int = Field(8, description="Hours to spread downloads over")


class ScheduledJobInfo(BaseModel):
    """Information about scheduled download job."""
    video_id: str
    title: Optional[str]
    scheduled_at: str
    position: int
    total: int


class QueueVideosResponse(BaseModel):
    """Response after queueing videos."""
    curator_list_id: int
    queued_count: int
    scheduled_jobs: List[ScheduledJobInfo]
    quota_used: int
    quota_limit: int
    spread_over_hours: int


class QuotaStatusResponse(BaseModel):
    """Daily quota status."""
    videos_downloaded_today: int
    quota_limit: int
    remaining: int


# Endpoints
@router.post("/enumerate", response_model=CuratorListResponse)
async def enumerate_playlist_channel(
    request: EnumerateRequest,
    db: Session = Depends(get_session)
):
    """
    Enumerate all videos from a YouTube playlist or channel (FAST - Phase 1).
    
    This uses --flat-playlist which is safe and fast (1 request regardless of size).
    Checks against existing videos in database to flag duplicates.
    
    Returns curator list with all videos and their status.
    """
    try:
        service = CuratorService(db)
        curator_list = service.enumerate_source(
            source_url=request.source_url,
            max_videos=request.max_videos
        )
        summary = service.get_curator_list_summary(curator_list.id)
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{curator_list_id}", response_model=CuratorListWithItemsResponse)
async def get_curator_list(
    curator_list_id: int,
    db: Session = Depends(get_session)
):
    """
    Get full curator list with all video items.
    
    This is for the KB catalog view to display the video list.
    """
    try:
        service = CuratorService(db)
        summary = service.get_curator_list_summary(curator_list_id)
        
        # Get all items
        items = db.query(CuratorListItem).filter(
            CuratorListItem.curator_list_id == curator_list_id
        ).order_by(CuratorListItem.position_in_list).all()
        
        items_response = [
            VideoItemResponse(
                id=item.id,
                video_id=item.video_id,
                title=item.title,
                duration_seconds=item.duration_seconds,
                upload_date=item.upload_date,
                position_in_list=item.position_in_list,
                already_downloaded=item.already_downloaded,
                has_transcript=item.has_transcript,
                transcript_type=item.transcript_type,
                user_selected=item.user_selected,
                user_excluded=item.user_excluded,
                queued_for_download=item.queued_for_download,
                error_message=item.error_message
            )
            for item in items
        ]
        
        return CuratorListWithItemsResponse(
            summary=CuratorListResponse(**summary),
            items=items_response
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{curator_list_id}/check-transcripts")
async def check_transcripts(
    curator_list_id: int,
    request: CheckTranscriptsRequest,
    db: Session = Depends(get_session)
):
    """
    Check transcript availability for selected videos (SELECTIVE - Phase 2).
    
    Only checks videos that are specified (or all unchecked if none specified).
    Uses rate limiting to avoid YouTube detection.
    """
    try:
        service = CuratorService(db)
        result = service.check_transcripts(
            curator_list_id=curator_list_id,
            video_ids=request.video_ids,
            rate_limit_delay=request.rate_limit_delay
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{curator_list_id}/queue-selected", response_model=QueueVideosResponse)
async def queue_selected_videos(
    curator_list_id: int,
    request: QueueVideosRequest,
    db: Session = Depends(get_session)
):
    """
    Queue selected videos for download (DRIP PROCESS - Phase 3).
    
    Spreads downloads over specified hours to avoid burst traffic.
    Enforces daily quota limits (default: 5 videos/day).
    
    Example: 5 videos over 8 hours = 1 video every 96 minutes
    """
    try:
        service = CuratorService(db)
        result = service.queue_selected_videos(
            curator_list_id=curator_list_id,
            video_ids=request.video_ids,
            user_id=request.user_id,
            spread_hours=request.spread_hours
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/quota/status", response_model=QuotaStatusResponse)
async def get_quota_status(
    user_id: Optional[str] = None,
    db: Session = Depends(get_session)
):
    """
    Get current daily download quota status.
    
    Returns how many videos have been downloaded today and remaining quota.
    """
    try:
        service = CuratorService(db)
        downloaded, limit = service.get_daily_quota_status(user_id)
        return QuotaStatusResponse(
            videos_downloaded_today=downloaded,
            quota_limit=limit,
            remaining=limit - downloaded
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{curator_list_id}/items/{video_id}/select")
async def toggle_video_selection(
    curator_list_id: int,
    video_id: str,
    selected: bool,
    db: Session = Depends(get_session)
):
    """
    Toggle video selection status.
    
    Used by UI when user clicks checkbox to select/deselect video.
    """
    try:
        item = db.query(CuratorListItem).filter(
            CuratorListItem.curator_list_id == curator_list_id,
            CuratorListItem.video_id == video_id
        ).first()
        
        if not item:
            raise HTTPException(status_code=404, detail="Video not found in curator list")
        
        item.user_selected = selected
        db.commit()
        
        return {"video_id": video_id, "user_selected": selected}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
