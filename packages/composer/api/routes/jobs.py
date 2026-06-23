from fastapi import APIRouter, Depends, HTTPException
import datetime as dt
from uuid import uuid4
from urllib.parse import urlparse, parse_qs
from sqlalchemy.orm import Session
from ..db import get_session
from ..models import Job, JobType, JobStatus
from ..schemas import JobCreate, JobRead
from ..config import settings
from ..services.queue import InMemoryQueue

router = APIRouter(prefix="/jobs", tags=["jobs"])
queue_ref: InMemoryQueue | None = None


def _detect_youtube_job_type(job_type: str, url: str) -> str:
    if job_type not in ("video", "playlist", "channel"):
        raise HTTPException(400, "Invalid job_type")

    try:
        parsed = urlparse(url)
        path = parsed.path.lower()
        query = parse_qs(parsed.query)

        if "v" in query or path.startswith("/shorts/") or parsed.hostname == "youtu.be":
            return "video"
        if "/playlist" in path or "list" in query:
            return "playlist"
        if "/@" in path or "/c/" in path or "/channel/" in path:
            return "channel"
    except Exception:
        pass

    return job_type

@router.post("/", response_model=JobRead)
def create_job(payload: JobCreate, db: Session = Depends(get_session)):
    job_type = _detect_youtube_job_type(payload.job_type, payload.url)
    job = Job(
        id=str(uuid4()),
        job_type=JobType(job_type),
        input_url=payload.url,
        kb_id=payload.kb_id,  # Link to Knowledge Base
        status=JobStatus.queued,
        max_items=1 if job_type == "video" else min(payload.max_items, settings.max_playlist_items) if payload.max_items else None,
        enrichment_enabled=payload.enrichment_enabled if payload.enrichment_enabled is not None else settings.enrichment_default,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    if queue_ref:
        queue_ref.enqueue({"job_id": job.id})
    return job

@router.get("/{job_id}")
def get_job(job_id: str, db: Session = Depends(get_session)):
    """
    Get job status with smart enumeration feedback.
    
    Returns enhanced response with:
    - Standard job fields
    - Smart enumeration statistics
    - User-friendly messages
    """
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    
    # Calculate smart enumeration stats
    requested = job.max_items or settings.default_max_items
    enumerated = job.items_discovered
    duplicates_skipped = job.items_skipped
    downloaded = job.items_processed
    new_found = downloaded + (enumerated - duplicates_skipped - downloaded) if enumerated > 0 else 0
    remaining_new = max(0, new_found - downloaded)
    
    # Generate user-friendly message
    message = None
    if job.status == JobStatus.success:
        if downloaded > 0:
            if remaining_new > 0:
                message = f"Found {new_found} new videos, downloaded {downloaded}, {remaining_new} remaining"
            else:
                message = f"Downloaded {downloaded} new videos"
        elif duplicates_skipped > 0:
            message = f"No new videos available ({duplicates_skipped} already downloaded)"
        else:
            message = "Job completed"
    elif job.status == JobStatus.running:
        message = f"Processing... ({downloaded}/{requested} downloaded)"
    elif job.status == JobStatus.error:
        message = job.error_message or "Job failed"
    
    # Return enhanced response
    from pydantic import BaseModel
    
    class EnhancedJobResponse(BaseModel):
        # Standard job fields
        id: str
        job_type: str
        input_url: str
        status: str
        kb_id: str | None
        requested_at: dt.datetime
        started_at: dt.datetime | None
        finished_at: dt.datetime | None
        error_message: str | None
        
        # Smart enumeration stats
        requested: int
        enumerated: int
        new_found: int
        duplicates_skipped: int
        downloaded: int
        remaining_new: int
        
        # User feedback
        message: str | None
        
        class Config:
            from_attributes = True
    
    return {
        "id": job.id,
        "job_type": job.job_type.value,
        "input_url": job.input_url,
        "status": job.status.value,
        "kb_id": job.kb_id,
        "requested_at": job.requested_at,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
        "error_message": job.error_message,
        "requested": requested,
        "enumerated": enumerated,
        "new_found": new_found,
        "duplicates_skipped": duplicates_skipped,
        "downloaded": downloaded,
        "remaining_new": remaining_new,
        "message": message
    }

@router.post("/{job_id}/cancel", response_model=JobRead)
def cancel_job(job_id: str, db: Session = Depends(get_session)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job.status in (JobStatus.success, JobStatus.error, JobStatus.canceled):
        return job
    job.status = JobStatus.canceled
    job.finished_at = dt.datetime.utcnow()
    db.commit()
    db.refresh(job)
    return job
