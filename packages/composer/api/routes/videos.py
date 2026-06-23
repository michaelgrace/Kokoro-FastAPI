from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session
from ..db import get_session
from ..models import Video, KBVideo, KnowledgeBase
from ..schemas import VideoRead, VideoListResponse
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from ..services.queue import InMemoryQueue
from ..routes import jobs as jobs_module
import uuid
from ..auth.supabase import AuthenticatedUser, get_optional_current_user

router = APIRouter(prefix="/videos", tags=["videos"])


def _should_scope_to_user(user: AuthenticatedUser | None) -> bool:
    return bool(user) and not user.is_admin


def _ensure_video_access(db: Session, video_id: str, user: AuthenticatedUser | None) -> None:
    if not _should_scope_to_user(user):
        return
    owned = db.scalar(
        select(func.count())
        .select_from(KBVideo)
        .join(KnowledgeBase, KBVideo.kb_id == KnowledgeBase.id)
        .where(
            and_(
                KBVideo.video_id == video_id,
                KnowledgeBase.created_by == user.user_id,
            )
        )
    )
    if not owned:
        raise HTTPException(404, "Not found")

@router.get("/", response_model=VideoListResponse)
def list_videos(
    page: int = 1,
    page_size: int = 20,
    user: AuthenticatedUser | None = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    if page < 1:
        page = 1
    if _should_scope_to_user(user):
        scoped_ids = (
            select(Video.video_id)
            .join(KBVideo, KBVideo.video_id == Video.video_id)
            .join(KnowledgeBase, KBVideo.kb_id == KnowledgeBase.id)
            .where(KnowledgeBase.created_by == user.user_id)
            .distinct()
            .subquery()
        )
        q = select(Video).join(scoped_ids, Video.video_id == scoped_ids.c.video_id)
        total = db.scalar(select(func.count()).select_from(scoped_ids)) or 0
    else:
        q = select(Video)
        total = db.scalar(select(func.count()).select_from(Video)) or 0
    items = db.execute(q.offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return VideoListResponse(items=items, total=total)

@router.get("/{video_id}", response_model=VideoRead)
def get_video(
    video_id: str,
    user: AuthenticatedUser | None = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    _ensure_video_access(db, video_id, user)
    v = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Not found")
    return v


@router.get("/{video_id}/srt")
def get_video_srt(
    video_id: str,
    user: AuthenticatedUser | None = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    _ensure_video_access(db, video_id, user)
    v: Video | None = db.get(Video, video_id)
    if not v or not v.srt_path:
        raise HTTPException(404, "SRT not found")
    return FileResponse(path=v.srt_path, filename=f"{video_id}.srt", media_type='text/plain')


@router.get("/{video_id}/transcript")
def get_video_transcript(
    video_id: str,
    format: str = Query(default="file", regex="^(file|json)$"),
    user: AuthenticatedUser | None = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    """
    Get video transcript or document content in different formats.
    - format=file (default): Returns raw SRT/VTT file for download (videos) or document file (documents)
    - format=json: Returns JSON with enriched transcript text (videos) or document content (documents)
    """
    _ensure_video_access(db, video_id, user)
    v: Video | None = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found")
    
    # Handle documents differently than videos
    if v.source_format == 'upload_document':
        if format == "json":
            # For documents, try to read raw content
            if not v.srt_path:
                raise HTTPException(404, "Document file not found")
            
            import os
            file_ext = os.path.splitext(v.srt_path)[1].lower()
            
            # For text-based documents, read content directly
            if file_ext in ['.txt', '.md']:
                try:
                    with open(v.srt_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    return JSONResponse({
                        "video_id": v.video_id,
                        "enhanced_transcript": content,
                        "is_enriched": False,
                        "source": "document",
                        "file_type": file_ext
                    })
                except Exception as e:
                    raise HTTPException(500, f"Failed to read document: {str(e)}")
            
            # For PDF/DOCX, return placeholder (proper extraction needs additional libraries)
            else:
                return JSONResponse({
                    "video_id": v.video_id,
                        "enhanced_transcript": "Document preview isn’t available yet. Please use Download file.",
                    "is_enriched": False,
                    "source": "document_placeholder",
                    "file_type": file_ext
                })
        else:
            # Return raw file (default behavior)
            if not v.srt_path:
                raise HTTPException(404, "Document file not found")
            import os
            from pathlib import Path
            from ..models import KBVideo, KnowledgeBase
            from ..utils.ragflow import get_ragflow_client

            ext = os.path.splitext(v.srt_path)[1].lower()
            media_types = {
                ".pdf": "application/pdf",
                ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ".txt": "text/plain",
                ".md": "text/markdown",
            }
            media_type = media_types.get(ext, "application/octet-stream")

            fname = v.title or f"{video_id}{ext}"
            # Render PDFs inline (browser viewer). Everything else downloads.
            disposition = "inline" if ext == ".pdf" else "attachment"
            headers = {"Content-Disposition": f'{disposition}; filename="{fname}"'}

            # Prefer local file when present.
            if os.path.exists(v.srt_path):
                return FileResponse(path=v.srt_path, media_type=media_type, headers=headers)

            # If the staged upload file was cleaned up, fall back to streaming from RAGFlow.
            ragflow_client = get_ragflow_client()
            if not ragflow_client.enabled:
                raise HTTPException(404, "Document file not found")

            kb_links = db.query(KBVideo).filter(KBVideo.video_id == video_id).all()
            if not kb_links:
                raise HTTPException(404, "Document file not found")

            # Use the first associated KB that has a dataset ID.
            dataset_id = None
            for link in kb_links:
                kb = db.get(KnowledgeBase, link.kb_id)
                if kb and kb.ragflow_dataset_id:
                    dataset_id = kb.ragflow_dataset_id
                    break

            if not dataset_id:
                raise HTTPException(404, "Document file not found")

            target_name = Path(v.srt_path).name
            try:
                import requests
                # 1) Find the document ID by filename
                docs_resp = requests.get(
                    f"{ragflow_client.api_url}/datasets/{dataset_id}/documents",
                    headers=ragflow_client._get_headers(),
                    params={"page": 1, "page_size": 200},
                    timeout=20,
                )
                if docs_resp.status_code != 200:
                    raise HTTPException(502, f"RAGFlow documents list failed: HTTP {docs_resp.status_code}")

                docs_json = docs_resp.json()
                if docs_json.get("code") != 0:
                    raise HTTPException(502, f"RAGFlow documents list failed: {docs_json.get('message')}")

                docs = (docs_json.get("data") or {}).get("docs") or []
                doc_id = None
                for doc in docs:
                    if (doc.get("name") or "").strip() == target_name:
                        doc_id = doc.get("id")
                        break

                if not doc_id:
                    raise HTTPException(404, "Document file not found")

                # 2) Stream the original file bytes from RAGFlow
                upstream_url = f"{ragflow_client.api_url}/datasets/{dataset_id}/documents/{doc_id}"
                upstream = requests.get(
                    upstream_url,
                    headers=ragflow_client._get_headers(),
                    stream=True,
                    timeout=60,
                )

                if upstream.status_code != 200:
                    raise HTTPException(502, f"RAGFlow document download failed: HTTP {upstream.status_code}")

                def iter_bytes():
                    try:
                        for chunk in upstream.iter_content(chunk_size=1024 * 256):
                            if chunk:
                                yield chunk
                    finally:
                        upstream.close()

                out_headers = dict(headers)
                content_length = upstream.headers.get("content-length")
                if content_length:
                    out_headers["Content-Length"] = content_length

                return StreamingResponse(iter_bytes(), media_type=media_type, headers=out_headers)

            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(502, f"Failed to proxy document from RAGFlow: {str(e)}")
    
    # Original video transcript logic
    if format == "json":
        # Return JSON with enriched transcript (or clean if enriched not available)
        transcript_text = v.transcript_text_enriched or v.transcript_text_clean
        if not transcript_text:
            raise HTTPException(404, "No transcript text available")
        return JSONResponse({
            "video_id": v.video_id,
            "enhanced_transcript": transcript_text,
            "is_enriched": bool(v.transcript_text_enriched),
            "source": "enriched" if v.transcript_text_enriched else "clean"
        })
    else:
        # Return raw file (default behavior for backward compatibility)
        if not v.srt_path:
            raise HTTPException(404, "Transcript file not found")
        import os
        ext = os.path.splitext(v.srt_path)[1].lower()
        media_type = 'text/plain'
        fname = f"{video_id}{ext}"
        return FileResponse(path=v.srt_path, filename=fname, media_type=media_type)


@router.delete("/{video_id}", status_code=204)
def delete_video(
    video_id: str,
    user: AuthenticatedUser | None = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    """
    Permanently delete content (video/audio/document) from the database AND RAGFlow.
    
    Note: 'video_id' parameter name is legacy - this deletes ANY content type:
    - YouTube videos
    - Uploaded audio files (MP3, WAV, M4A)
    - Uploaded video files (MP4, MOV)
    - Uploaded documents (PDF, DOCX, TXT, MD)
    
    CASCADE DELETE:
    1. Delete from RAGFlow (if uploaded) - via document IDs in transcript_chunks
    2. Delete from database (cascades to kb_videos, transcript_chunks)
    """
    from ..models import TranscriptChunk, KBVideo, KnowledgeBase
    from ..utils.ragflow import get_ragflow_client
    
    _ensure_video_access(db, video_id, user)
    v: Video | None = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Content not found")
    
    # STEP 1: Delete from RAGFlow (if uploaded)
    # Get transcript chunks with ragflow_document_id for this video
    chunks_with_ragflow = db.query(TranscriptChunk).filter(
        TranscriptChunk.video_id == video_id,
        TranscriptChunk.ragflow_document_id.isnot(None)
    ).all()
    
    if chunks_with_ragflow:
        # Get the KB associations to find dataset IDs
        kb_videos = db.query(KBVideo).filter(KBVideo.video_id == video_id).all()
        
        if kb_videos:
            ragflow_client = get_ragflow_client()
            
            for kb_video in kb_videos:
                # Get the KB to find ragflow_dataset_id
                kb = db.get(KnowledgeBase, kb_video.kb_id)
                if kb and kb.ragflow_dataset_id:
                    # Delete each chunk's document from RAGFlow
                    for chunk in chunks_with_ragflow:
                        if chunk.ragflow_document_id:
                            success = ragflow_client.delete_document(
                                dataset_id=kb.ragflow_dataset_id,
                                document_id=chunk.ragflow_document_id
                            )
                            if success:
                                print(f"[OK] Deleted RAGFlow doc {chunk.ragflow_document_id} from dataset {kb.ragflow_dataset_id}")
                            else:
                                print(f"[WARN] Failed to delete RAGFlow doc {chunk.ragflow_document_id}")
    
    # STEP 2: Delete from database (cascades to kb_videos and transcript_chunks)
    db.delete(v)
    db.commit()
    
    print(f"[OK] Deleted video {video_id} and all related data")
    return None  # 204 No Content


@router.put("/{video_id}/transcript")
def update_video_transcript(
    video_id: str,
    data: dict,
    user: AuthenticatedUser | None = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    _ensure_video_access(db, video_id, user)
    """Update the enriched transcript text for a video."""
    v: Video | None = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found")
    
    enhanced_transcript = data.get("enhanced_transcript")
    if not enhanced_transcript:
        raise HTTPException(400, "enhanced_transcript field is required")
    
    # Update the enriched transcript in the database
    v.transcript_text_enriched = enhanced_transcript
    v.gpt_enhanced = True
    db.commit()
    
    # TODO: Re-upload to RAGFlow if video is in a KB
    # This would require looking up kb_videos and calling RAGFlow API
    
    return JSONResponse({
        "success": True,
        "video_id": video_id,
        "message": "Transcript updated successfully"
    })


@router.post("/{video_id}/transcribe")
def enqueue_transcribe(
    video_id: str,
    user: AuthenticatedUser | None = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    _ensure_video_access(db, video_id, user)
    v: Video | None = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found")
    # Enqueue a transcribe job: reuse jobs table semantics by creating a job_subtype
    from uuid import uuid4
    from ..models import Job, JobType, JobStatus
    job = Job(id=str(uuid4()), job_type=JobType.video, input_url=v.source_url, status=JobStatus.queued, job_subtype='transcribe')
    db.add(job)
    db.commit()
    db.refresh(job)
    # Use dynamic lookup to avoid stale imported None
    if getattr(jobs_module, 'queue_ref', None):
        jobs_module.queue_ref.enqueue({"job_id": job.id})
    return JSONResponse({"id": job.id})

@router.get("/missing/subtitles", response_model=VideoListResponse)
def list_missing_subtitles(
    page: int = 1,
    page_size: int = 20,
    user: AuthenticatedUser | None = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    if page < 1:
        page = 1
    q = select(Video).where((Video.manual_sub_available == False) & (Video.auto_sub_available == False))  # noqa: E712
    if _should_scope_to_user(user):
        q = (
            q.join(KBVideo, KBVideo.video_id == Video.video_id)
            .join(KnowledgeBase, KBVideo.kb_id == KnowledgeBase.id)
            .where(KnowledgeBase.created_by == user.user_id)
            .distinct()
        )
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    items = db.execute(q.offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return VideoListResponse(items=items, total=total)


@router.get("/{video_id}/duplicates", response_model=VideoListResponse)
def find_duplicate_transcripts(video_id: str, db: Session = Depends(get_session)):
    """Find all videos with the same transcript content as the given video."""
    v: Video | None = db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video not found")
    if not v.transcript_hash:
        raise HTTPException(404, "Video has no transcript hash")
    
    # Find all videos with the same transcript hash, excluding the current video
    q = select(Video).where(
        (Video.transcript_hash == v.transcript_hash) & 
        (Video.video_id != video_id)
    )
    items = db.execute(q).scalars().all()
    return VideoListResponse(items=items, total=len(items))


@router.get("/duplicates/summary")
def get_duplicate_summary(db: Session = Depends(get_session)):
    """Get a summary of all duplicate transcript groups."""
    from sqlalchemy import and_
    
    # Find all transcript hashes that appear in multiple videos
    duplicate_hashes = db.execute(
        select(Video.transcript_hash, func.count(Video.video_id).label('count'))
        .where(Video.transcript_hash.isnot(None))
        .group_by(Video.transcript_hash)
        .having(func.count(Video.video_id) > 1)
    ).all()
    
    duplicate_groups = []
    for hash_val, count in duplicate_hashes:
        # Get all videos with this hash
        videos = db.execute(
            select(Video).where(Video.transcript_hash == hash_val)
        ).scalars().all()
        
        # Group by channel to show cross-channel duplicates
        channels = {}
        for video in videos:
            if video.channel_id not in channels:
                channels[video.channel_id] = []
            channels[video.channel_id].append({
                'video_id': video.video_id,
                'title': video.title,
                'srt_path': video.srt_path
            })
        
        duplicate_groups.append({
            'transcript_hash': hash_val,
            'total_videos': count,
            'channels': channels,
            'cross_channel': len(channels) > 1
        })
    
    return {
        'total_duplicate_groups': len(duplicate_groups),
        'duplicate_groups': duplicate_groups
    }


@router.get("/duplicates/cross-channel")
def get_cross_channel_duplicates(db: Session = Depends(get_session)):
    """Find transcripts that appear across multiple channels."""
    from sqlalchemy import distinct
    
    # Find transcript hashes that appear in multiple channels
    cross_channel_hashes = db.execute(
        select(Video.transcript_hash)
        .where(Video.transcript_hash.isnot(None))
        .group_by(Video.transcript_hash)
        .having(func.count(distinct(Video.channel_id)) > 1)
    ).scalars().all()
    
    cross_channel_groups = []
    for hash_val in cross_channel_hashes:
        videos = db.execute(
            select(Video).where(Video.transcript_hash == hash_val)
        ).scalars().all()
        
        channels = {}
        for video in videos:
            if video.channel_id not in channels:
                channels[video.channel_id] = []
            channels[video.channel_id].append({
                'video_id': video.video_id,
                'title': video.title,
                'source_url': video.source_url
            })
        
        cross_channel_groups.append({
            'transcript_hash': hash_val,
            'channels': channels,
            'channel_count': len(channels)
        })
    
    return {
        'total_cross_channel_groups': len(cross_channel_groups),
        'cross_channel_groups': cross_channel_groups
    }


@router.post("/{video_id}/chunks")
def create_video_chunks(
    video_id: str,
    kb_id: str | None = None,
    db: Session = Depends(get_session)
):
    """
    Process video transcript into chunks with timestamps.
    
    Workflow:
    1. Find video and its transcript file
    2. Extract words with timestamps (Whisper JSON or SRT)
    3. Create intelligent chunks with overlap
    4. Compute hashes for deduplication
    5. Store chunks in database
    6. Optionally link to Knowledge Base
    
    Args:
        video_id: Video ID to process
        kb_id: Optional Knowledge Base ID to associate chunks with
    
    Returns:
        Chunk statistics and deduplication metrics
    """
    from ..services.chunking import TranscriptChunker, get_dedup_cache
    from ..models import TranscriptChunk as DBChunk, KBVideo, Video
    from datetime import datetime
    import os
    
    # Get video
    video = db.get(Video, video_id)
    if not video:
        raise HTTPException(404, f"Video '{video_id}' not found")
    
    if not video.srt_path:
        raise HTTPException(400, f"Video '{video_id}' has no transcript file")
    
    # Check if transcript file exists
    if not os.path.exists(video.srt_path):
        raise HTTPException(404, f"Transcript file not found: {video.srt_path}")
    
    # Initialize chunker
    chunker = TranscriptChunker(
        target_chunk_size=200,
        min_chunk_size=50,
        max_chunk_size=400,
        overlap_size=20
    )
    
    # Process transcript into chunks
    chunks = chunker.chunk_from_file(video.srt_path)
    
    if not chunks:
        raise HTTPException(400, f"Failed to extract chunks from {video.srt_path}")
    
    # Load deduplication cache
    dedup_cache = get_dedup_cache()
    dedup_cache.load_from_database(db)
    
    # Store chunks in database
    new_chunks = 0
    duplicate_chunks = 0
    duplicate_of_ids = {}
    
    for chunk in chunks:
        # Check for duplicates
        is_dup = dedup_cache.is_duplicate(chunk.chunk_hash)
        
        if is_dup:
            duplicate_chunks += 1
            # Find original chunk
            original = db.execute(
                select(DBChunk).where(DBChunk.chunk_hash == chunk.chunk_hash)
            ).scalar_one_or_none()
            
            if original:
                duplicate_of_ids[chunk.chunk_hash] = original.id
        
        # Store chunk (even if duplicate, for tracking)
        db_chunk = DBChunk(
            id=str(uuid.uuid4()),
            video_id=video_id,
            text=chunk.text,
            chunk_hash=chunk.chunk_hash,
            start_time=chunk.start_time,
            end_time=chunk.end_time,
            word_count=chunk.word_count,
            confidence=chunk.confidence,
            duplicate_of=duplicate_of_ids.get(chunk.chunk_hash),
            quality_score=None,  # TODO: Implement quality scoring
            ragflow_uploaded=False,
            created_at=datetime.utcnow()
        )
        
        db.add(db_chunk)
        
        if not is_dup:
            new_chunks += 1
            dedup_cache.add(chunk.chunk_hash, {'video_id': video_id})
    
    # Update KB relationship if provided
    if kb_id:
        kb_video = db.execute(
            select(KBVideo).where(
                and_(KBVideo.kb_id == kb_id, KBVideo.video_id == video_id)
            )
        ).scalar_one_or_none()
        
        if kb_video:
            kb_video.chunks_uploaded = True
        else:
            # Create KB relationship if it doesn't exist
            kb_video = KBVideo(
                kb_id=kb_id,
                video_id=video_id,
                added_at=datetime.utcnow(),
                frameworks_extracted=False,
                chunks_uploaded=True
            )
            db.add(kb_video)
    
    db.commit()
    
    return {
        'video_id': video_id,
        'total_chunks': len(chunks),
        'new_chunks': new_chunks,
        'duplicate_chunks': duplicate_chunks,
        'deduplication_rate': f"{(duplicate_chunks / len(chunks) * 100):.1f}%" if chunks else "0%",
        'kb_id': kb_id,
        'transcript_file': video.srt_path
    }


@router.post("/{video_id}/deduplicate")
def deduplicate_video_chunks(
    video_id: str,
    tier: int = Query(1, ge=1, le=3, description="Deduplication tier (1=hash, 2=semantic, 3=quality)"),
    db: Session = Depends(get_session)
):
    """
    Deduplicate chunks for a specific video using specified tier.
    
    Tiers:
    1. Hash-based exact match (fast, 100% accuracy)
    2. Semantic similarity using embeddings (90%+ similarity)
    3. Quality-based selection (keep best version per duplicate group)
    
    Returns deduplication statistics for this video.
    """
    from ..services.deduplication import DeduplicationService
    
    # Verify video exists
    video = db.get(Video, video_id)
    if not video:
        raise HTTPException(404, f"Video '{video_id}' not found")
    
    dedup_service = DeduplicationService(db)
    
    # Run appropriate tier
    if tier == 1:
        stats = dedup_service.deduplicate_tier1_hash(video_id=video_id)
    elif tier == 2:
        stats = dedup_service.deduplicate_tier2_semantic(video_id=video_id)
    elif tier == 3:
        stats = dedup_service.deduplicate_tier3_quality(video_id=video_id)
    else:
        raise HTTPException(400, f"Invalid tier: {tier}. Must be 1, 2, or 3")
    
    return {
        'video_id': video_id,
        'tier': tier,
        'stats': stats
    }


@router.post("/{video_id}/extract-frameworks")
def extract_video_frameworks(
    video_id: str,
    kb_id: str = Query(..., description="Knowledge Base ID to store frameworks in"),
    db: Session = Depends(get_session)
):
    """
    Extract storytelling frameworks from a specific video using GPT-4.
    
    Requires:
    - kb_id query parameter (frameworks must belong to a Knowledge Base)
    
    Returns extraction statistics including frameworks found and cost.
    """
    from ..services.framework_extraction import FrameworkExtractor
    from ..models import KnowledgeBase
    
    # Verify video exists
    video = db.get(Video, video_id)
    if not video:
        raise HTTPException(404, f"Video '{video_id}' not found")
    
    # Verify KB exists
    kb = db.get(KnowledgeBase, kb_id)
    if not kb:
        raise HTTPException(404, f"Knowledge Base '{kb_id}' not found")
    
    extractor = FrameworkExtractor(db)
    
    if not extractor.enabled:
        raise HTTPException(
            503,
            "Framework extraction not available - OpenAI API key not configured"
        )
    
    result = extractor.extract_frameworks_from_video(
        video_id=video_id,
        kb_id=kb_id
    )
    
    return result
