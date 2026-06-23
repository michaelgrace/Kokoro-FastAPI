"""
File upload endpoints for documents, audio, and video
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from sqlalchemy.orm import Session
import os
import shutil
import uuid
from pathlib import Path
from typing import Optional
import logging

from ..db import get_session
from ..models import Job, Video, KnowledgeBase, KBVideo
from ..routes import jobs  # Import module, not queue_ref directly
from ..auth.supabase import AuthenticatedUser, get_optional_current_user

router = APIRouter(prefix="/files", tags=["files"])
logger = logging.getLogger(__name__)

# Upload directories
UPLOAD_BASE = Path("/app/uploads")
DOCUMENT_DIR = UPLOAD_BASE / "documents"
MEDIA_DIR = UPLOAD_BASE / "media"

# Create directories
DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

# Supported formats
DOCUMENT_FORMATS = {
    '.pdf': 'application/pdf',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.txt': 'text/plain',
    '.md': 'text/markdown'
}

AUDIO_FORMATS = {
    '.mp3': 'audio/mpeg',
    '.wav': 'audio/wav',
    '.m4a': 'audio/mp4',
    '.mp4': 'video/mp4',
    '.mov': 'video/quicktime'
}

# File size limits
MAX_DOCUMENT_SIZE = 50 * 1024 * 1024  # 50 MB
MAX_MEDIA_SIZE = 500 * 1024 * 1024    # 500 MB


def _should_scope_to_user(user: AuthenticatedUser | None) -> bool:
    return bool(user) and not user.is_admin


def _get_kb_or_404(db: Session, kb_id: str, user: AuthenticatedUser | None) -> KnowledgeBase:
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id)
    if _should_scope_to_user(user):
        kb = kb.filter(KnowledgeBase.created_by == user.user_id)
    kb = kb.first()
    if not kb:
        raise HTTPException(status_code=404, detail=f"Knowledge base {kb_id} not found")
    return kb


@router.post("/upload/document")
async def upload_document(
    file: UploadFile = File(...),
    kb_id: str = Form(...),
    title: Optional[str] = Form(None),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Upload a document (PDF, DOCX, TXT, MD) for ingestion
    
    Args:
        file: Document file
        kb_id: Knowledge base ID to add document to
        title: Optional custom title (defaults to filename)
    
    Returns:
        job_id: ID for tracking ingestion progress
    """
    
    # Validate knowledge base exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Validate file extension
    suffix = Path(file.filename).suffix.lower()
    if suffix not in DOCUMENT_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format: {suffix}. Supported: {', '.join(DOCUMENT_FORMATS.keys())}"
        )
    
    # Read and validate file size
    file_content = await file.read()
    if len(file_content) > MAX_DOCUMENT_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large: {len(file_content)} bytes. Max size: 50 MB"
        )
    
    # Generate unique file ID (no hyphens, max 32 chars for video_id column)
    file_id = str(uuid.uuid4()).replace('-', '')[:32]
    file_path = DOCUMENT_DIR / f"{file_id}{suffix}"
    
    logger.info(f"Saving document {file.filename} to {file_path}")
    with open(file_path, 'wb') as f:
        f.write(file_content)
    
    # Create Video record (using existing schema fields)
    # TODO: Add migration to add content_type, file_path, file_format, file_size fields
    video = Video(
        video_id=file_id,
        title=title or file.filename,
        source_url=f"file://{file_path}",  # Using source_url to store file path
        srt_path=str(file_path),           # Temporary: store file path here
        source_format='upload_document',   # Using source_format to indicate upload type
        # Note: duration field doesn't exist - OK for documents
    )
    db.add(video)
    db.flush()
    
    # Link document to knowledge base (many-to-many relationship)
    kb_video = KBVideo(
        kb_id=kb.id,
        video_id=video.video_id,
        frameworks_extracted=False,
        chunks_uploaded=False
    )
    db.add(kb_video)
    db.flush()
    
    logger.info(f"Linked document {video.video_id} to KB {kb.id}")
    
    # Create Job for document processing
    job = Job(
        id=str(uuid.uuid4()),  # Required primary key
        job_type='video',  # Using 'video' enum value (closest match for single file)
        job_subtype='document_upload',  # Distinguishes from YouTube downloads
        input_url=f"file://{file_path}",
        kb_id=kb.id,
        status='queued'
    )
    db.add(job)
    db.commit()
    
    logger.info(f"Created job {job.id} for document {video.video_id}")
    
    # Queue for processing
    if jobs.queue_ref:
        jobs.queue_ref.enqueue({'job_id': job.id})
        logger.info(f"Queued job {job.id} for processing")
    else:
        logger.warning(f"Queue not initialized - job {job.id} created but not queued")
    
    return {
        'job_id': job.id,
        'video_id': video.video_id,
        'filename': file.filename,
        'size': len(file_content),
        'format': suffix,
        'kb_id': kb_id,
        'status': 'queued'
    }


@router.post("/upload/audio")
async def upload_audio(
    file: UploadFile = File(...),
    kb_id: str = Form(...),
    title: Optional[str] = Form(None),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Upload audio/video file for Whisper transcription and ingestion
    
    Args:
        file: Audio/video file (MP3, WAV, M4A, MP4, MOV)
        kb_id: Knowledge base ID to add transcript to
        title: Optional custom title (defaults to filename)
    
    Returns:
        job_id: ID for tracking transcription and ingestion progress
    """
    
    # Validate knowledge base exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Validate file extension
    suffix = Path(file.filename).suffix.lower()
    if suffix not in AUDIO_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format: {suffix}. Supported: {', '.join(AUDIO_FORMATS.keys())}"
        )
    
    # Read and validate file size
    file_content = await file.read()
    if len(file_content) > MAX_MEDIA_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large: {len(file_content)} bytes. Max size: 500 MB"
        )
    
    # Generate unique file ID (no hyphens, max 32 chars for video_id column)
    file_id = str(uuid.uuid4()).replace('-', '')[:32]
    file_path = MEDIA_DIR / f"{file_id}{suffix}"
    
    logger.info(f"Saving media {file.filename} ({len(file_content)} bytes) to {file_path}")
    with open(file_path, 'wb') as f:
        f.write(file_content)
    
    # Create Video record (will be populated after transcription)
    video = Video(
        video_id=file_id,
        title=title or file.filename,
        source_url=f"file://{file_path}",
        srt_path=str(file_path),  # Store media file path
        source_format='upload_audio',  # Indicates audio/video upload
        selected_sub_kind=None,  # No subtitles - will transcribe with Whisper
    )
    db.add(video)
    db.flush()
    
    # Link video to knowledge base (many-to-many relationship)
    kb_video = KBVideo(
        kb_id=kb.id,
        video_id=video.video_id,
        frameworks_extracted=False,
        chunks_uploaded=False
    )
    db.add(kb_video)
    db.flush()
    
    logger.info(f"Linked video {video.video_id} to KB {kb.id}")
    
    # Create Job for audio transcription
    job = Job(
        id=str(uuid.uuid4()),  # Required primary key
        job_type='video',  # Using 'video' enum value (closest match for single file)
        job_subtype='audio_upload',  # Distinguishes from YouTube downloads
        input_url=f"file://{file_path}",
        kb_id=kb.id,
        status='queued'
    )
    db.add(job)
    db.commit()
    
    logger.info(f"Created job {job.id} for audio transcription {video.video_id}")
    
    # Queue for processing (will trigger Whisper transcription)
    if jobs.queue_ref:
        jobs.queue_ref.enqueue({'job_id': job.id})
        logger.info(f"Queued job {job.id} for processing")
    else:
        logger.warning(f"Queue not initialized - job {job.id} created but not queued")
    
    return {
        'job_id': job.id,
        'video_id': video.video_id,
        'filename': file.filename,
        'size': len(file_content),
        'format': suffix,
        'kb_id': kb_id,
        'status': 'queued',
        'message': 'Audio file queued for Whisper transcription'
    }


@router.get("/health")
def health_check():
    """Health check for file upload service"""
    return {
        "status": "healthy",
        "document_dir": str(DOCUMENT_DIR),
        "media_dir": str(MEDIA_DIR),
        "document_dir_exists": DOCUMENT_DIR.exists(),
        "media_dir_exists": MEDIA_DIR.exists()
    }
