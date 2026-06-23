"""Knowledge Base API endpoints for Composer functionality."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_, desc
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
import uuid
import logging
import json
from pathlib import Path
from datetime import datetime

from ..db import get_session
from ..models import KnowledgeBase, KBVideo, Video, TranscriptChunk, Framework, GeneratedScript, Job, YtPlaylistItem, YtPlaylistSource, ContentItem
from ..auth.supabase import AuthenticatedUser, get_optional_current_user
from ..schemas import (
    KnowledgeBaseCreate,
    KnowledgeBaseUpdate,
    KnowledgeBaseRead,
    KnowledgeBaseListResponse,
    KBVideoCreate,
    KBVideoRead,
    VideoRead,
    VideoWithKBInfo
)
from ..utils.ragflow import get_ragflow_client
from ..utils.admin_config import resolve_admin_config_path

logger = logging.getLogger(__name__)

# Note: get_optional_current_user enforces auth only when COMPOSER_AUTH_MODE != off.
router = APIRouter(
    prefix="/knowledge-bases",
    tags=["knowledge-bases"],
    dependencies=[Depends(get_optional_current_user)],
)


def _should_scope_to_user(user: Optional[AuthenticatedUser]) -> bool:
    return bool(user) and not user.is_admin


def _get_kb_or_404(db: Session, kb_id: str, user: Optional[AuthenticatedUser]) -> KnowledgeBase:
    stmt = select(KnowledgeBase).where(KnowledgeBase.id == kb_id)
    if _should_scope_to_user(user):
        stmt = stmt.where(KnowledgeBase.created_by == user.user_id)

    kb = db.execute(stmt).scalar_one_or_none()
    if not kb:
        raise HTTPException(404, f"Knowledge Base '{kb_id}' not found")
    return kb


def _require_admin(user: Optional[AuthenticatedUser]) -> None:
    # In COMPOSER_AUTH_MODE=off, user is None and we allow admin utilities.
    # In supabase mode, user is required; non-admins are blocked.
    if user and not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")


# Load RAPTOR config from JSON file (admin-configurable)
def get_raptor_config() -> dict:
    """Load RAPTOR settings from config file.
    
    Settings are admin-configurable in /app/config/raptor_config.json.
    Includes prompt, max_token, threshold, max_cluster, random_seed.
    """
    config_path = resolve_admin_config_path("raptor_config.json")
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
            return {
                "use_raptor": config.get("enabled", True),
                "prompt": config.get("prompt", "Please summarize the following paragraphs. Be careful with the numbers, do not make things up. Paragraphs as following:\n{cluster_content}\nThe above is the content you need to summarize."),
                "max_token": config.get("max_token", 256),
                "threshold": config.get("threshold", 0.1),
                "max_cluster": config.get("max_cluster", 64),
                "random_seed": config.get("random_seed", 0)
            }
    except Exception as e:
        logger.warning(f"Failed to load raptor_config.json, using defaults: {e}")
        return {"use_raptor": True}


@router.post("/", response_model=KnowledgeBaseRead, status_code=201)
def create_knowledge_base(
    kb_data: KnowledgeBaseCreate,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Create a new Knowledge Base with optional RAGFlow dataset integration.
    
    Automatically creates a corresponding RAGFlow dataset if RAGFlow is enabled.
    """
    # Check for duplicate name
    existing_stmt = select(KnowledgeBase).where(KnowledgeBase.name == kb_data.name)
    if _should_scope_to_user(user):
        existing_stmt = existing_stmt.where(KnowledgeBase.created_by == user.user_id)
    existing = db.execute(existing_stmt).scalar_one_or_none()
    
    if existing:
        raise HTTPException(409, f"Knowledge Base with name '{kb_data.name}' already exists")
    
    # Create RAGFlow dataset if enabled (or use provided ID)
    ragflow_dataset_id = kb_data.ragflow_dataset_id
    ragflow_chat_id = None
    ragflow_client = get_ragflow_client()
    
    # Only create in RAGFlow if not already provided
    if not ragflow_dataset_id and ragflow_client.enabled:
        # IMPORTANT: Configuration defined in docs/KB-CHAT-PROVISIONING-CONFIG.md
        # Do NOT change these values without updating that document
        dataset = ragflow_client.create_dataset(
            name=kb_data.name,
            description=kb_data.description or "",
            # NOTE: Do NOT force an embedding model here.
            # RAGFlow enforces per-tenant model authorization; a hard-coded model
            # (e.g. OpenAI embeddings) will fail when the tenant hasn't configured it.
            # Omitting `embedding_model` uses the tenant default (typically authorized).
            chunk_method="naive",  # API value for "General" in UI - handles PDFs + TXT
            parser_config={
                # CHUNK SIZE: 1280 tokens - balanced for mixed content (PDFs + transcripts)
                # Smaller than 1536 (transcript-optimized) but larger than 512 (default)
                "chunk_token_num": 1280,
                
                # PDF PARSER: DeepDoc - extracts structure from PDFs (headers, sections)
                # For TXT files, this setting is ignored
                "layout_recognize": "DeepDOC",
                
                # DELIMITERS: Newline - natural paragraph boundaries
                "delimiter": "\n",
                
                # EXCEL: Don't convert to HTML (cleaner text extraction)
                "html4excel": False,
                
                # QUALITY ENHANCEMENTS: Generate keywords and questions for better retrieval
                "auto_keywords": 4,  # Extract 4 keywords per chunk
                "auto_questions": 2,  # Generate 2 questions per chunk
                
                # TAG COUNT: Top N tags for categorization
                "topn_tags": 3,
                
                # RAPTOR: Hierarchical summarization for better overview queries
                # Settings loaded from /app/config/raptor_config.json (admin-configurable)
                # Includes custom prompt optimized for life coaching/personal development content
                "raptor": get_raptor_config(),
                
                # GRAPHRAG: Disabled (knowledge graph - heavy compute, enable per-KB if needed)
                "graphrag": {"use_graphrag": False}
            }
        )
        if not dataset:
            raise HTTPException(
                status_code=502,
                detail=(
                    "Failed to create RAGFlow dataset for this knowledge base. "
                    "Check RAGFlow tenant model authorization/config."
                ),
            )

        ragflow_dataset_id = dataset.get("id")

        # SEED DOCUMENT STRATEGY:
        # RAGFlow requires at least one parsed document before a Chat can be created.
        # We upload a small seed document that parses quickly, enabling immediate Chat creation.
        # This seed doc contains KB metadata and can be left in place (tiny footprint).
        seed_content = f"""Knowledge Base: {kb_data.display_name}

Description: {kb_data.description or 'No description provided.'}

This is a seed document created automatically when the knowledge base was provisioned.
It enables the Chat Assistant feature for this knowledge base.

Created: {datetime.utcnow().isoformat()}
"""

        seed_doc_id = ragflow_client.upload_document_and_get_id(
            dataset_id=ragflow_dataset_id,
            document_name=f"_seed_{kb_data.name}.txt",
            content=seed_content,
            auto_parse=True  # Triggers parsing immediately
        )

        if seed_doc_id:
            # Wait for seed document to finish parsing (polls RAGFlow API)
            # Seed docs are tiny (~200 bytes), should parse in <10 seconds
            parsed = ragflow_client.wait_for_document_parsed(
                dataset_id=ragflow_dataset_id,
                document_id=seed_doc_id,
                timeout_seconds=30,  # Max wait time
                poll_interval=1.0    # Check every second
            )

            if not parsed:
                logger.warning(f"Seed document parsing timeout for KB {kb_data.name}, chat may not be created")

        # Create associated Chat for this KB (for Explore Ideas mode)
        # Uses defaults from create_chat() - Gemini 2.5 Pro, Cohere rerank, etc.
        chat = ragflow_client.create_chat(
            name=f"{kb_data.display_name} Chat",
            dataset_ids=[ragflow_dataset_id],
            description=f"Chat assistant for {kb_data.display_name} knowledge base"
            # Other settings use optimized defaults from create_chat()
        )
        if chat:
            ragflow_chat_id = chat.get("id")
    
    # Create KB
    kb = KnowledgeBase(
        id=str(uuid.uuid4()),
        name=kb_data.name,
        display_name=kb_data.display_name,
        description=kb_data.description,
        created_by=user.user_id if user else None,
        ragflow_dataset_id=ragflow_dataset_id,
        ragflow_chat_id=ragflow_chat_id,
        total_videos=0,
        total_chunks=0,
        total_frameworks=0,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    db.add(kb)
    db.commit()
    db.refresh(kb)
    
    return kb


@router.get("", response_model=KnowledgeBaseListResponse)
@router.get("/", response_model=KnowledgeBaseListResponse)
def list_knowledge_bases(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sync_ragflow: bool = Query(True, description="Sync names/counts from RAGFlow (source of truth)"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    List all Knowledge Bases with pagination and statistics.
    
    Returns KBs sorted by most recently updated first.
    Each KB includes actual asset count from kb_videos table.
    
    When sync_ragflow=True (default), fetches fresh names and document counts
    from RAGFlow and updates PostgreSQL if they differ. This ensures the UI
    always shows current RAGFlow data without manual sync.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    query = select(KnowledgeBase)
    if _should_scope_to_user(user):
        query = query.where(KnowledgeBase.created_by == user.user_id)
    query = query.order_by(desc(KnowledgeBase.updated_at))
    
    # Get total count
    total_stmt = select(func.count()).select_from(KnowledgeBase)
    if _should_scope_to_user(user):
        total_stmt = total_stmt.where(KnowledgeBase.created_by == user.user_id)
    total = db.scalar(total_stmt) or 0
    
    # Get paginated items
    kbs = db.execute(
        query.offset((page - 1) * page_size).limit(page_size)
    ).scalars().all()
    
    # Sync with RAGFlow if enabled (fetch fresh names/counts)
    if sync_ragflow:
        ragflow_client = get_ragflow_client()
        if ragflow_client.enabled:
            try:
                # Fetch all RAGFlow datasets in one call
                import requests
                response = requests.get(
                    f"{ragflow_client.api_url}/datasets",
                    headers=ragflow_client._get_headers(),
                    params={"page": 1, "page_size": 100},
                    timeout=10
                )
                
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        # Build lookup by RAGFlow dataset ID
                        data = result.get("data")
                        datasets = []
                        if isinstance(data, dict):
                            datasets = data.get("items") or data.get("datasets") or data.get("data") or []
                        elif isinstance(data, list):
                            datasets = data

                        ragflow_datasets = {ds["id"]: ds for ds in datasets if isinstance(ds, dict) and ds.get("id")}
                        
                        # Update each KB with RAGFlow data
                        for kb in kbs:
                            # Always use local kb_videos count (source of truth for UI)
                            # RAGFlow may have documents not tracked in db-composer (seed docs, manual uploads)
                            actual_count = db.scalar(
                                select(func.count())
                                .select_from(KBVideo)
                                .where(KBVideo.kb_id == kb.id)
                            ) or 0
                            kb.total_videos = actual_count
                            
                            # But sync KB name from RAGFlow if it changed
                            if kb.ragflow_dataset_id and kb.ragflow_dataset_id in ragflow_datasets:
                                rf_data = ragflow_datasets[kb.ragflow_dataset_id]
                                rf_name = rf_data.get("name", "")
                                
                                # Update name if different (RAGFlow is source of truth for names)
                                if rf_name and rf_name != kb.name:
                                    logger.info(f"Syncing KB name: '{kb.name}' -> '{rf_name}'")
                                    kb.name = rf_name
                                    kb.display_name = rf_name
                                    kb.updated_at = datetime.utcnow()
                        
                        # Commit any name changes
                        db.commit()
                        
            except Exception as e:
                logger.warning(f"Could not sync with RAGFlow: {e}. Using cached data.")
                # Fall back to local counts
                for kb in kbs:
                    actual_count = db.scalar(
                        select(func.count())
                        .select_from(KBVideo)
                        .where(KBVideo.kb_id == kb.id)
                    ) or 0
                    kb.total_videos = actual_count
    else:
        # No RAGFlow sync - use local kb_videos count
        for kb in kbs:
            actual_count = db.scalar(
                select(func.count())
                .select_from(KBVideo)
                .where(KBVideo.kb_id == kb.id)
            ) or 0
            kb.total_videos = actual_count
    
    return KnowledgeBaseListResponse(items=kbs, total=total)


@router.get("/{kb_id}", response_model=KnowledgeBaseRead)
def get_knowledge_base(
    kb_id: str,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    """Get a single Knowledge Base by ID with current statistics."""
    return _get_kb_or_404(db, kb_id, user)


@router.put("/{kb_id}", response_model=KnowledgeBaseRead)
def update_knowledge_base(
    kb_id: str,
    kb_data: KnowledgeBaseUpdate,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Update a Knowledge Base's metadata.
    
    Updates name, display_name, and description. Name changes are synced from RAGFlow.
    """
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Update fields
    if kb_data.name:
        kb.name = kb_data.name
        # Also update display_name if not explicitly provided
        if not kb_data.display_name:
            kb.display_name = kb_data.name
    if kb_data.display_name:
        kb.display_name = kb_data.display_name
    if kb_data.description is not None:
        kb.description = kb_data.description
    
    kb.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(kb)
    
    return kb


@router.post("/{kb_id}/enable-raptor")
def enable_raptor_for_kb(
    kb_id: str,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Enable RAPTOR (hierarchical summarization) on an existing Knowledge Base.
    
    RAPTOR creates pre-computed summaries at cluster/topic levels which:
    - Reduces token costs for overview queries ("summarize all", "themes across")
    - Improves retrieval for high-level questions
    - One-time compute cost, ongoing retrieval benefits
    
    Note: RAPTOR processing happens asynchronously in RAGFlow.
    Documents already in the KB will be reprocessed.
    """
    kb = _get_kb_or_404(db, kb_id, user)
    
    if not kb.ragflow_dataset_id:
        raise HTTPException(400, f"Knowledge Base '{kb_id}' has no RAGFlow dataset")
    
    ragflow_client = get_ragflow_client()
    if not ragflow_client.enabled:
        raise HTTPException(503, "RAGFlow is not enabled")
    
    # Update RAGFlow dataset to enable RAPTOR
    result = ragflow_client.update_dataset(
        dataset_id=kb.ragflow_dataset_id,
        parser_config={
            "raptor": {"use_raptor": True}
        }
    )
    
    if not result:
        raise HTTPException(500, "Failed to enable RAPTOR in RAGFlow")
    
    logger.info(f"✅ Enabled RAPTOR for KB '{kb.name}' (RAGFlow dataset: {kb.ragflow_dataset_id})")
    
    return {
        "success": True,
        "message": f"RAPTOR enabled for '{kb.display_name}'. Documents will be reprocessed with hierarchical summaries.",
        "kb_id": kb_id,
        "ragflow_dataset_id": kb.ragflow_dataset_id
    }


@router.delete("/{kb_id}", status_code=204)
def delete_knowledge_base(
    kb_id: str,
    delete_ragflow: bool = Query(True, description="When true, also deletes the associated RAGFlow dataset/chat"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    """
    Delete a Knowledge Base and all related data.
    
    Cascades to: kb_videos, transcript_chunks, frameworks, generated_scripts.
    Does NOT delete the videos themselves (only the relationship).
    """
    kb = _get_kb_or_404(db, kb_id, user)

    # Best-effort: delete RAGFlow chat + dataset first so we don't orphan assets.
    # NOTE: This cannot be truly atomic across DB + RAGFlow, but we treat dataset delete as a precondition.
    if delete_ragflow:
        ragflow_client = get_ragflow_client()
        if ragflow_client.enabled and kb.ragflow_dataset_id:
            if kb.ragflow_chat_id:
                deleted, err = ragflow_client.delete_chat_detailed(kb.ragflow_chat_id)
                if not deleted:
                    if err and err.get("http_status") == 404:
                        logger.info(
                            "RAGFlow chat already missing during KB delete (continuing): kb_id=%s chat_id=%s",
                            kb.id,
                            kb.ragflow_chat_id,
                        )
                    else:
                        logger.warning(
                            "Failed to delete RAGFlow chat for KB delete (continuing): kb_id=%s chat_id=%s err=%s",
                            kb.id,
                            kb.ragflow_chat_id,
                            err,
                        )

            deleted, err = ragflow_client.delete_dataset_detailed(kb.ragflow_dataset_id)
            if not deleted:
                # If dataset is already gone, proceed with DB deletion (no orphan risk).
                if err and err.get("http_status") == 404:
                    logger.info(
                        "RAGFlow dataset already missing during KB delete (continuing): kb_id=%s dataset_id=%s",
                        kb.id,
                        kb.ragflow_dataset_id,
                    )
                else:
                    raise HTTPException(
                        status_code=502,
                        detail=(
                            f"Failed to delete RAGFlow dataset for KB '{kb.name}'. "
                            f"dataset_id='{kb.ragflow_dataset_id}' error={err}"
                        ),
                    )
    
    # Unlink any jobs that referenced this KB so DB deletion is not blocked.
    # Jobs are historical ingestion records; we keep them and just null out kb_id.
    db.query(Job).filter(Job.kb_id == kb.id).update({Job.kb_id: None}, synchronize_session=False)

    # Generated scripts are KB-scoped and cannot exist without a KB.
    # (The generated_scripts.kb_id FK is not ON DELETE CASCADE.)
    db.query(GeneratedScript).filter(GeneratedScript.kb_id == kb.id).delete(synchronize_session=False)

    db.delete(kb)
    db.commit()
    
    return None


@router.post("/{kb_id}/create-chat", response_model=KnowledgeBaseRead)
def create_chat_for_kb(
    kb_id: str,
    llm_model: str = Query("gpt-4o-mini@OpenAI", description="LLM model for the chat"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Create a RAGFlow Chat for an existing Knowledge Base.
    
    Use this for KBs that were created before Chat API integration,
    or to recreate a deleted chat. If chat already exists, returns existing KB.
    """
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Check if chat already exists
    if kb.ragflow_chat_id:
        return kb
    
    # Verify dataset exists
    if not kb.ragflow_dataset_id:
        raise HTTPException(400, f"Knowledge Base '{kb_id}' has no RAGFlow dataset. Cannot create chat.")
    
    ragflow_client = get_ragflow_client()
    if not ragflow_client.enabled:
        raise HTTPException(503, "RAGFlow integration is disabled")
    
    # Create the chat
    chat = ragflow_client.create_chat(
        name=f"{kb.display_name} Chat",
        dataset_ids=[kb.ragflow_dataset_id],
        llm_model=llm_model,
        description=f"Chat assistant for {kb.display_name} knowledge base"
    )
    
    if not chat:
        raise HTTPException(500, "Failed to create RAGFlow chat")
    
    # Update KB with chat ID
    kb.ragflow_chat_id = chat.get("id")
    kb.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(kb)
    
    return kb


@router.post("/backfill-chats", response_model=dict)
def backfill_chats_for_all_kbs(
    llm_model: Optional[str] = Query(None, description="LLM model for chats (uses create_chat default if not specified)"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Create RAGFlow Chats for all existing KBs that don't have one.
    
    Admin utility to backfill chats for KBs created before Chat API integration.
    Returns count of chats created and any failures.
    
    If llm_model is not specified, uses the default from create_chat() (currently Gemini 2.5 Pro).
    """
    _require_admin(user)

    ragflow_client = get_ragflow_client()
    if not ragflow_client.enabled:
        raise HTTPException(503, "RAGFlow integration is disabled")
    
    # Get all KBs without chat_id but with dataset_id
    kbs_without_chat = db.execute(
        select(KnowledgeBase)
        .where(KnowledgeBase.ragflow_dataset_id.isnot(None))
        .where(KnowledgeBase.ragflow_chat_id.is_(None))
    ).scalars().all()
    
    created = 0
    failed = []
    
    for kb in kbs_without_chat:
        # Build kwargs - only include llm_model if explicitly provided
        chat_kwargs = {
            "name": f"{kb.display_name} Chat",
            "dataset_ids": [kb.ragflow_dataset_id],
            "description": f"Chat assistant for {kb.display_name} knowledge base"
        }
        if llm_model:
            chat_kwargs["llm_model"] = llm_model
        
        chat = ragflow_client.create_chat(**chat_kwargs)
        
        if chat:
            kb.ragflow_chat_id = chat.get("id")
            kb.updated_at = datetime.utcnow()
            created += 1
        else:
            failed.append({"kb_id": kb.id, "name": kb.name})
    
    db.commit()
    
    return {
        "total_processed": len(kbs_without_chat),
        "chats_created": created,
        "failed": failed
    }


@router.post("/{kb_id}/parse-documents", response_model=dict)
def parse_kb_documents(
    kb_id: str,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Trigger parsing for all UNSTART documents in a Knowledge Base.
    
    RAGFlow does NOT auto-parse uploaded documents. This endpoint finds all
    documents in UNSTART state and triggers their parsing.
    
    Returns count of documents that had parsing triggered.
    """
    import requests
    
    kb = _get_kb_or_404(db, kb_id, user)
    
    if not kb.ragflow_dataset_id:
        raise HTTPException(400, f"KB '{kb.name}' has no RAGFlow dataset")
    
    ragflow_client = get_ragflow_client()
    if not ragflow_client.enabled:
        raise HTTPException(503, "RAGFlow integration is disabled")
    
    # Get all documents in dataset
    try:
        response = requests.get(
            f"{ragflow_client.api_url}/datasets/{kb.ragflow_dataset_id}/documents",
            headers=ragflow_client._get_headers(),
            timeout=30
        )
        
        if response.status_code != 200:
            raise HTTPException(502, f"Failed to fetch documents from RAGFlow: {response.status_code}")
        
        result = response.json()
        if result.get("code") != 0:
            raise HTTPException(502, f"RAGFlow error: {result.get('message')}")
        
        docs = result.get("data", {}).get("docs", [])
        
        # Find documents that need parsing (UNSTART or CANCEL state)
        unstarted_docs = [doc for doc in docs if doc.get("run") in ["UNSTART", "CANCEL"]]
        
        if not unstarted_docs:
            return {
                "kb_id": kb_id,
                "kb_name": kb.name,
                "total_documents": len(docs),
                "documents_parsed": 0,
                "message": "All documents are already parsed or parsing"
            }
        
        # Trigger parsing for all unstarted documents
        doc_ids = [doc["id"] for doc in unstarted_docs]
        success = ragflow_client.trigger_parsing(kb.ragflow_dataset_id, doc_ids)
        
        if success:
            return {
                "kb_id": kb_id,
                "kb_name": kb.name,
                "total_documents": len(docs),
                "documents_parsed": len(doc_ids),
                "document_ids": doc_ids,
                "message": f"Parsing triggered for {len(doc_ids)} document(s)"
            }
        else:
            raise HTTPException(502, "Failed to trigger parsing in RAGFlow")
            
    except requests.exceptions.RequestException as e:
        raise HTTPException(502, f"RAGFlow connection error: {str(e)}")


@router.get("/{kb_id}/videos", response_model=List[VideoWithKBInfo])
def list_kb_videos(
    kb_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    channel_filter: Optional[str] = Query(None, description="Filter by channel name"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    List all videos in a Knowledge Base with pagination.
    
    Returns full Video objects with KB metadata (added_at) and YT playlist status for UI badges.
    Supports filtering by channel for YouTube videos.
    """
    from sqlalchemy.orm import outerjoin
    
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Get videos with kb_videos metadata and YT playlist status
    query = (
        select(
            Video, 
            KBVideo.added_at,
            YtPlaylistItem.status,
            YtPlaylistItem.queue_position,
            YtPlaylistItem.error_message,
            YtPlaylistItem.transcript_status
        )
        .join(KBVideo, Video.video_id == KBVideo.video_id)
        .outerjoin(YtPlaylistItem, Video.video_id == YtPlaylistItem.video_id)
        .where(KBVideo.kb_id == kb_id)
    )
    
    # Apply channel filter if provided
    if channel_filter:
        query = query.where(Video.channel_name == channel_filter)
    
    query = query.order_by(desc(KBVideo.added_at))
    
    results = db.execute(
        query.offset((page - 1) * page_size).limit(page_size)
    ).all()
    
    # Combine Video, KB metadata, and YT status into response
    videos_with_kb_info = []
    for video, added_at, yt_status, queue_pos, error_msg, transcript_status in results:
        video_dict = video.__dict__.copy()
        video_dict['added_at'] = added_at
        
        # Add YT playlist status for UI badges (YouTube videos only)
        # Check if video has channel_id (all YouTube videos have this)
        if video.channel_id:
            # Determine badge status
            if yt_status == 'in_kb' or (not yt_status and added_at):
                video_dict['yt_status'] = 'in_kb'
            elif yt_status == 'queued':
                video_dict['yt_status'] = 'queued'
                video_dict['yt_queue_position'] = queue_pos
            elif yt_status == 'rejected':
                video_dict['yt_status'] = 'rejected'
            elif yt_status == 'failed':
                video_dict['yt_status'] = 'failed'
                video_dict['yt_failed_reason'] = error_msg
            else:
                video_dict['yt_status'] = 'discovered'
            
            video_dict['yt_transcript_status'] = transcript_status
        
        videos_with_kb_info.append(video_dict)
    
    return videos_with_kb_info


@router.get("/{kb_id}/generated-content")
def list_kb_generated_content(
    kb_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    List all generated content items added to a Knowledge Base.
    
    Returns ContentItem records where kb_id matches and in_kb=True.
    Separate from videos endpoint to maintain clean data models.
    """
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Query content items in this KB
    query = (
        select(ContentItem)
        .where(and_(
            ContentItem.kb_id == kb_id,
            ContentItem.in_kb == True
        ))
        .order_by(desc(ContentItem.kb_added_at))
    )
    
    # Get total count
    total = db.execute(
        select(func.count(ContentItem.id))
        .where(and_(
            ContentItem.kb_id == kb_id,
            ContentItem.in_kb == True
        ))
    ).scalar()
    
    # Get paginated results
    items = db.execute(
        query.offset((page - 1) * page_size).limit(page_size)
    ).scalars().all()
    
    return {
        "items": [
            {
                "id": item.id,
                "type": item.type,
                "title": item.title,
                "content": item.content,
                "word_count": item.word_count,
                "cost_usd": float(item.cost_usd) if item.cost_usd else 0,
                "llm_used": item.llm_used,
                "in_kb": item.in_kb,
                "kb_id": item.kb_id,
                "kb_added_at": item.kb_added_at.isoformat() if item.kb_added_at else None,
                "ragflow_document_id": item.ragflow_document_id,
                "created_at": item.created_at.isoformat(),
                "updated_at": item.updated_at.isoformat() if item.updated_at else None
            }
            for item in items
        ],
        "total": total,
        "page": page,
        "page_size": page_size
    }


@router.post("/{kb_id}/videos", response_model=KBVideoRead, status_code=201)
def add_video_to_kb(
    kb_id: str,
    video_data: KBVideoCreate,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Add a video to a Knowledge Base.
    
    Creates kb_videos relationship. Video must already exist in videos table.
    Increments kb.total_videos counter.
    """
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Verify video exists
    video = db.get(Video, video_data.video_id)
    if not video:
        raise HTTPException(404, f"Video '{video_data.video_id}' not found")
    
    # Check if relationship already exists
    existing = db.execute(
        select(KBVideo).where(
            and_(
                KBVideo.kb_id == kb_id,
                KBVideo.video_id == video_data.video_id
            )
        )
    ).scalar_one_or_none()
    
    if existing:
        raise HTTPException(409, f"Video '{video_data.video_id}' already in Knowledge Base")
    
    # Create relationship
    kb_video = KBVideo(
        kb_id=kb_id,
        video_id=video_data.video_id,
        added_at=datetime.utcnow(),
        frameworks_extracted=False,
        chunks_uploaded=False
    )
    
    db.add(kb_video)
    
    # Update KB statistics
    kb.total_videos += 1
    kb.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(kb_video)
    
    return kb_video


@router.delete("/{kb_id}/videos/{video_id}", status_code=204)
def remove_video_from_kb(
    kb_id: str,
    video_id: str,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Remove a video from a Knowledge Base.
    
    Deletes kb_videos relationship. Does NOT delete the video itself.
    Decrements kb.total_videos counter.
    """
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Get relationship
    kb_video = db.execute(
        select(KBVideo).where(
            and_(
                KBVideo.kb_id == kb_id,
                KBVideo.video_id == video_id
            )
        )
    ).scalar_one_or_none()
    
    if not kb_video:
        raise HTTPException(404, f"Video '{video_id}' not in Knowledge Base")
    
    db.delete(kb_video)
    
    # Update KB statistics
    if kb.total_videos > 0:
        kb.total_videos -= 1
    kb.updated_at = datetime.utcnow()
    
    db.commit()
    
    return None


@router.get("/{kb_id}/stats")
def get_kb_stats(
    kb_id: str,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session),
):
    """
    Get detailed statistics for a Knowledge Base.
    
    Returns:
        - Total videos, chunks, frameworks
        - Recent activity (last 10 videos added)
        - RAGFlow dataset status
        - Storage metrics
    """
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Get chunk statistics
    total_chunks = db.scalar(
        select(func.count())
        .select_from(TranscriptChunk)
        .join(KBVideo, TranscriptChunk.video_id == KBVideo.video_id)
        .where(KBVideo.kb_id == kb_id)
    ) or 0
    
    # Get framework count
    total_frameworks = db.scalar(
        select(func.count())
        .select_from(Framework)
        .where(Framework.kb_id == kb_id)
    ) or 0
    
    # Get generated script count
    total_scripts = db.scalar(
        select(func.count())
        .select_from(GeneratedScript)
        .where(GeneratedScript.kb_id == kb_id)
    ) or 0
    
    # Get recent videos (last 10 added)
    recent_videos = db.execute(
        select(Video.video_id, Video.title, KBVideo.added_at)
        .join(KBVideo, Video.video_id == KBVideo.video_id)
        .where(KBVideo.kb_id == kb_id)
        .order_by(desc(KBVideo.added_at))
        .limit(10)
    ).all()
    
    # Get RAGFlow status if available
    ragflow_status = None
    if kb.ragflow_dataset_id:
        ragflow_client = get_ragflow_client()
        if ragflow_client.enabled:
            dataset_info = ragflow_client.get_dataset_info(kb.ragflow_dataset_id)
            if dataset_info:
                ragflow_status = {
                    "dataset_id": kb.ragflow_dataset_id,
                    "status": "connected",
                    "documents": dataset_info.get("document_count", 0)
                }
    
    return {
        "kb_id": kb.id,
        "name": kb.name,
        "display_name": kb.display_name,
        "total_videos": kb.total_videos,
        "total_chunks": total_chunks,
        "total_frameworks": total_frameworks,
        "total_scripts": total_scripts,
        "created_at": kb.created_at,
        "updated_at": kb.updated_at,
        "recent_videos": [
            {
                "video_id": v.video_id,
                "title": v.title,
                "added_at": v.added_at
            }
            for v in recent_videos
        ],
        "ragflow_status": ragflow_status
    }


@router.post("/{kb_id}/process-videos")
def process_kb_videos(
    kb_id: str,
    upload_to_ragflow: bool = True,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Process all videos in a Knowledge Base:
    1. Chunk transcripts with timestamps
    2. Deduplicate chunks
    3. Upload unique chunks to RAGFlow
    
    Args:
        kb_id: Knowledge Base ID
        upload_to_ragflow: Whether to upload chunks to RAGFlow after processing
    
    Returns:
        Processing statistics for all videos
    """
    from ..services.chunking import TranscriptChunker, get_dedup_cache
    from ..models import TranscriptChunk as DBChunk
    from ..utils.ragflow import get_ragflow_client
    import uuid as uuid_lib
    import os
    
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Get all videos in KB
    kb_videos = db.execute(
        select(KBVideo)
        .where(KBVideo.kb_id == kb_id)
        .order_by(KBVideo.added_at)
    ).scalars().all()
    
    if not kb_videos:
        raise HTTPException(400, f"Knowledge Base '{kb_id}' has no videos")
    
    # Initialize services
    chunker = TranscriptChunker(
        target_chunk_size=200,
        min_chunk_size=50,
        max_chunk_size=400,
        overlap_size=20
    )
    dedup_cache = get_dedup_cache()
    dedup_cache.load_from_database(db)
    
    ragflow_client = get_ragflow_client() if upload_to_ragflow else None
    
    # Process each video
    stats = {
        'total_videos': len(kb_videos),
        'processed_videos': 0,
        'failed_videos': 0,
        'total_chunks': 0,
        'new_chunks': 0,
        'duplicate_chunks': 0,
        'uploaded_to_ragflow': 0,
        'errors': []
    }
    
    for kb_video in kb_videos:
        video = db.get(Video, kb_video.video_id)
        if not video or not video.srt_path:
            stats['failed_videos'] += 1
            stats['errors'].append(f"Video {kb_video.video_id}: No transcript")
            continue
        
        if not os.path.exists(video.srt_path):
            stats['failed_videos'] += 1
            stats['errors'].append(f"Video {kb_video.video_id}: Transcript file not found")
            continue
        
        try:
            # Process transcript
            chunks = chunker.chunk_from_file(video.srt_path)
            stats['total_chunks'] += len(chunks)
            
            # Store chunks
            for chunk in chunks:
                is_dup = dedup_cache.is_duplicate(chunk.chunk_hash)
                
                if is_dup:
                    stats['duplicate_chunks'] += 1
                    # Find original
                    original = db.execute(
                        select(DBChunk).where(DBChunk.chunk_hash == chunk.chunk_hash)
                    ).scalar_one_or_none()
                    duplicate_of = original.id if original else None
                else:
                    stats['new_chunks'] += 1
                    duplicate_of = None
                    dedup_cache.add(chunk.chunk_hash, {'video_id': video.video_id})
                
                # Store chunk
                db_chunk = DBChunk(
                    id=str(uuid_lib.uuid4()),
                    video_id=video.video_id,
                    text=chunk.text,
                    chunk_hash=chunk.chunk_hash,
                    start_time=chunk.start_time,
                    end_time=chunk.end_time,
                    word_count=chunk.word_count,
                    confidence=chunk.confidence,
                    duplicate_of=duplicate_of,
                    quality_score=None,
                    ragflow_uploaded=False,
                    created_at=datetime.utcnow()
                )
                db.add(db_chunk)
                
                # Upload to RAGFlow if unique and enabled
                if not is_dup and ragflow_client and ragflow_client.enabled and kb.ragflow_dataset_id:
                    # Build metadata
                    metadata = {
                        'video_id': video.video_id,
                        'video_title': video.title,
                        'channel_id': video.channel_id,
                        'channel_name': video.channel_name,
                        'timestamp_start': chunk.start_time,
                        'timestamp_end': chunk.end_time,
                        'duration': chunk.duration,
                        'word_count': chunk.word_count,
                        'kb_id': kb_id,
                        'kb_name': kb.name,
                        'timestamped_url': f"{video.source_url}&t={int(chunk.start_time)}s" if video.source_url else None
                    }
                    
                    # Upload chunk
                    document_name = f"{video.video_id}_chunk_{chunk.start_time:.1f}s.txt"
                    success = ragflow_client.upload_document(
                        dataset_id=kb.ragflow_dataset_id,
                        document_name=document_name,
                        content=chunk.text,
                        metadata=metadata
                    )
                    
                    if success:
                        db_chunk.ragflow_uploaded = True
                        stats['uploaded_to_ragflow'] += 1
            
            # Update KB video status
            kb_video.chunks_uploaded = True
            stats['processed_videos'] += 1
            
        except Exception as e:
            stats['failed_videos'] += 1
            stats['errors'].append(f"Video {kb_video.video_id}: {str(e)}")
    
    # Update KB statistics
    kb.total_chunks = stats['new_chunks']  # Only count unique chunks
    kb.updated_at = datetime.utcnow()
    
    db.commit()
    
    return stats


@router.post("/{kb_id}/deduplicate")
def deduplicate_kb_chunks(
    kb_id: str,
    tier: int = Query(1, ge=1, le=3, description="Deduplication tier (1=hash, 2=semantic, 3=quality)"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Deduplicate chunks in a Knowledge Base using specified tier.
    
    Tiers:
    1. Hash-based exact match (fast, 100% accuracy)
    2. Semantic similarity using embeddings (90%+ similarity)
    3. Quality-based selection (keep best version per duplicate group)
    
    Returns deduplication statistics.
    """
    from ..services.deduplication import DeduplicationService
    
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    dedup_service = DeduplicationService(db)
    
    # Run appropriate tier
    if tier == 1:
        stats = dedup_service.deduplicate_tier1_hash(kb_id=kb_id)
    elif tier == 2:
        stats = dedup_service.deduplicate_tier2_semantic(kb_id=kb_id)
    elif tier == 3:
        stats = dedup_service.deduplicate_tier3_quality(kb_id=kb_id)
    else:
        raise HTTPException(400, f"Invalid tier: {tier}. Must be 1, 2, or 3")
    
    # Update KB updated_at
    kb.updated_at = datetime.utcnow()
    db.commit()
    
    return {
        'kb_id': kb_id,
        'tier': tier,
        'stats': stats
    }


@router.get("/{kb_id}/deduplication-stats")
def get_kb_deduplication_stats(
    kb_id: str,
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Get current deduplication statistics for a Knowledge Base.
    
    Shows:
    - Total chunks
    - Unique chunks (no duplicate_of set)
    - Duplicate chunks (have duplicate_of set)
    - Duplicate groups
    - Deduplication rate
    """
    from ..services.deduplication import DeduplicationService
    
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    dedup_service = DeduplicationService(db)
    stats = dedup_service.get_deduplication_stats(kb_id=kb_id)
    
    return stats


@router.post("/{kb_id}/extract-frameworks")
def extract_kb_frameworks(
    kb_id: str,
    max_videos: Optional[int] = Query(None, description="Limit number of videos to process (for testing)"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Extract storytelling frameworks from all videos in a Knowledge Base using GPT-4.
    
    Analyzes video transcripts to identify reusable patterns:
    - Hooks (attention-grabbing opening techniques)
    - Structures (narrative flow patterns)
    - Techniques (callbacks, contrast, metaphors)
    - Styles (tonal and presentational approaches)
    
    Returns extraction statistics including cost and token usage.
    """
    from ..services.framework_extraction import FrameworkExtractor
    
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    extractor = FrameworkExtractor(db)
    
    if not extractor.enabled:
        raise HTTPException(
            503,
            "Framework extraction not available - OpenAI API key not configured"
        )
    
    stats = extractor.extract_frameworks_from_kb(kb_id=kb_id, max_videos=max_videos)
    
    # Update KB statistics
    from sqlalchemy import func
    from ..models import Framework as FrameworkModel
    kb.total_frameworks = db.scalar(
        select(func.count())
        .select_from(FrameworkModel)
        .where(FrameworkModel.kb_id == kb_id)
    ) or 0
    kb.updated_at = datetime.utcnow()
    db.commit()
    
    return stats


@router.get("/{kb_id}/frameworks")
def list_kb_frameworks(
    kb_id: str,
    category: Optional[str] = Query(None, description="Filter by category: hook, structure, technique, style"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    List all frameworks in a Knowledge Base with optional category filter.
    
    Returns frameworks sorted by usage count (most used first).
    """
    from ..models import Framework as FrameworkModel
    from ..schemas import FrameworkRead, FrameworkListResponse
    
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Build query
    query = select(FrameworkModel).where(FrameworkModel.kb_id == kb_id)
    
    if category:
        query = query.where(FrameworkModel.category == category)
    
    query = query.order_by(desc(FrameworkModel.usage_count), FrameworkModel.name)
    
    # Get total count
    total = db.scalar(
        select(func.count())
        .select_from(query.subquery())
    ) or 0
    
    # Get paginated items
    frameworks = db.execute(
        query.offset((page - 1) * page_size).limit(page_size)
    ).scalars().all()
    
    return FrameworkListResponse(items=frameworks, total=total)


# ============================================================================
# CONTENT GENERATION ENDPOINTS (Phase 6)
# ============================================================================

@router.post("/{kb_id}/generate", response_model=dict)
def generate_content(
    kb_id: str,
    request: dict,  # ContentGenerationRequest
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    Generate new content using knowledge base + frameworks + GPT-4.
    
    Creates a video script by:
    1. Querying RAGFlow for relevant chunks
    2. Loading applicable frameworks
    3. Generating script with GPT-4
    4. Storing result in database
    
    Returns generation results with script data and metadata.
    """
    from ..services.content_generation import ContentGenerator
    from ..schemas import ContentGenerationRequest, ContentGenerationResponse
    
    # Validate request
    gen_request = ContentGenerationRequest(**request)
    
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Initialize generator
    generator = ContentGenerator(db)
    
    if not generator.enabled:
        raise HTTPException(
            503,
            "Content generation not available - OpenAI API key not configured"
        )
    
    # Generate script
    result = generator.generate_script(
        kb_id=kb_id,
        topic=gen_request.topic,
        target_length=gen_request.target_length,
        tone=gen_request.tone,
        framework_ids=gen_request.framework_ids,
        model=gen_request.model
    )
    
    return result


@router.get("/{kb_id}/scripts", response_model=dict)
def list_kb_scripts(
    kb_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    db: Session = Depends(get_session)
):
    """
    List generated scripts for a knowledge base.
    
    Returns paginated list of scripts with metadata.
    """
    # Verify KB exists
    kb = _get_kb_or_404(db, kb_id, user)
    
    # Query scripts
    query = select(GeneratedScript).where(GeneratedScript.kb_id == kb_id).order_by(desc(GeneratedScript.created_at))
    
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    
    scripts = db.execute(
        query.offset((page - 1) * page_size).limit(page_size)
    ).scalars().all()
    
    # Convert to dict format
    items = []
    for script in scripts:
        items.append({
            'id': script.id,
            'title': script.title,
            'topic': script.topic,
            'content': script.content,  # JSON string with hook, main_content, conclusion
            'output_format': script.output_format,
            'frameworks_used': script.frameworks_used,  # JSON array
            'word_count': script.word_count,
            'tokens_used': script.tokens_used,
            'actual_cost_usd': script.actual_cost_usd,
            'created_at': script.created_at.isoformat() if script.created_at else None
        })
    
    return {'items': items, 'total': total}


@router.get("/scripts/{script_id}", response_model=dict)
def get_script(
    script_id: str,
    db: Session = Depends(get_session)
):
    """
    Get a generated script by ID with full content.
    
    Returns script data including title, hook, main content, conclusion, etc.
    """
    from ..services.content_generation import ContentGenerator
    
    generator = ContentGenerator(db)
    result = generator.get_script(script_id)
    
    if not result:
        raise HTTPException(404, f"Script '{script_id}' not found")
    
    return result
