from __future__ import annotations
from sqlalchemy import String, Text, Enum, Boolean, DateTime, Date, Integer, Float, ForeignKey, Index, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, date
import enum
import uuid
from .db import Base

class SubtitleKind(enum.Enum):
    manual = "manual"
    auto = "auto"
    whisper_future = "whisper_future"

class JobStatus(enum.Enum):
    queued = "queued"
    running = "running"
    success = "success"
    error = "error"
    partial = "partial"
    canceled = "canceled"

class JobType(enum.Enum):
    video = "video"
    playlist = "playlist"
    channel = "channel"

class Video(Base):
    __tablename__ = "videos"
    video_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    channel_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    channel_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    source_url: Mapped[str] = mapped_column(Text)
    playlist_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    manual_sub_available: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_sub_available: Mapped[bool] = mapped_column(Boolean, default=False)
    selected_sub_kind: Mapped[SubtitleKind | None] = mapped_column(Enum(SubtitleKind), nullable=True)
    transcript_hash: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    transcript_text_clean: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcript_text_enriched: Mapped[str | None] = mapped_column(Text, nullable=True)
    enrichment_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    enrichment_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    language: Mapped[str] = mapped_column(String(16), default="en")
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    first_ingested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # SRT metadata
    srt_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    srt_kind: Mapped[str | None] = mapped_column(String(32), nullable=True)
    srt_generated: Mapped[bool] = mapped_column(Boolean, default=False)
    # Processing metadata
    source_format: Mapped[str | None] = mapped_column(String(16), nullable=True)  # 'vtt', 'json3', 'whisper'
    had_punctuation: Mapped[bool | None] = mapped_column(Boolean, nullable=True)  # Did source have punctuation?
    gpt_enhanced: Mapped[bool | None] = mapped_column(Boolean, nullable=True)  # Was GPT punctuation applied?
    processing_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)  # Total processing time
    format_priority: Mapped[int | None] = mapped_column(Integer, nullable=True)  # Format selection rank
    duplicate_group: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)  # Duplicate detection
    # Cost tracking
    estimated_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)  # Estimated tokens for GPT
    estimated_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)  # Estimated cost in USD
    actual_tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)  # Actual tokens from GPT API
    # Quick tracking fields (Phase 1 - Basic failure tracking)
    processing_status: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)  # 'success', 'failed', 'partial', 'skipped'
    failure_reason: Mapped[str | None] = mapped_column(String(128), nullable=True)  # 'no_subtitles', 'api_error', 'parsing_error', 'quality_check_failed'
    whisper_source: Mapped[str | None] = mapped_column(String(32), nullable=True)  # 'local_gpu', 'online_api', 'fallback'
    # Duration (from yt-dlp metadata)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)  # Video duration in seconds

class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    job_type: Mapped[JobType] = mapped_column(Enum(JobType))
    input_url: Mapped[str] = mapped_column(Text)
    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus), default=JobStatus.queued)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    items_discovered: Mapped[int] = mapped_column(Integer, default=0)
    items_processed: Mapped[int] = mapped_column(Integer, default=0)
    items_skipped: Mapped[int] = mapped_column(Integer, default=0)
    max_items: Mapped[int | None] = mapped_column(Integer, nullable=True)
    enrichment_enabled: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    # optional job subtype for special handling (e.g., 'transcribe')
    job_subtype: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # Composer integration (Phase 1)
    kb_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("knowledge_bases.id"), nullable=True, index=True)
    extract_frameworks: Mapped[bool] = mapped_column(Boolean, default=False)
    chunk_dedup_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

# ============================================================================
# COMPOSER MODELS (Phase 1 - Database Foundation)
# ============================================================================

class KnowledgeBase(Base):
    """Knowledge base for content generation"""
    __tablename__ = "knowledge_bases"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(256), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # RAGFlow integration
    ragflow_dataset_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    ragflow_chat_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)  # For Chat API
    
    # Statistics
    total_videos: Mapped[int] = mapped_column(Integer, default=0)
    total_chunks: Mapped[int] = mapped_column(Integer, default=0)
    total_frameworks: Mapped[int] = mapped_column(Integer, default=0)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False, index=True)  # user_id for multi-tenant isolation
    
    # Relationships
    kb_videos: Mapped[list["KBVideo"]] = relationship("KBVideo", back_populates="knowledge_base", cascade="all, delete-orphan")
    frameworks: Mapped[list["Framework"]] = relationship("Framework", back_populates="knowledge_base", cascade="all, delete-orphan")
    generated_scripts: Mapped[list["GeneratedScript"]] = relationship("GeneratedScript", back_populates="knowledge_base")


class KBVideo(Base):
    """Many-to-many relationship between KBs and Videos"""
    __tablename__ = "kb_videos"
    
    kb_id: Mapped[str] = mapped_column(String(36), ForeignKey("knowledge_bases.id", ondelete="CASCADE"), primary_key=True)
    video_id: Mapped[str] = mapped_column(String(32), ForeignKey("videos.video_id", ondelete="CASCADE"), primary_key=True, index=True)
    
    # Tracking
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    frameworks_extracted: Mapped[bool] = mapped_column(Boolean, default=False)
    chunks_uploaded: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Relationships
    knowledge_base: Mapped["KnowledgeBase"] = relationship("KnowledgeBase", back_populates="kb_videos")
    video: Mapped["Video"] = relationship("Video")


class TranscriptChunk(Base):
    """Chunk-level transcript storage with deduplication"""
    __tablename__ = "transcript_chunks"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    video_id: Mapped[str] = mapped_column(String(32), ForeignKey("videos.video_id"), nullable=False, index=True)
    
    # Content
    text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)  # SHA256 of normalized text
    
    # Timestamps (for source attribution + clip extraction)
    start_time: Mapped[float | None] = mapped_column(Float, nullable=True)  # seconds
    end_time: Mapped[float | None] = mapped_column(Float, nullable=True)    # seconds
    
    # Quality metrics
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)  # Transcription confidence (0.0-1.0)
    word_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    has_punctuation: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Deduplication tracking
    duplicate_of: Mapped[str | None] = mapped_column(String(36), ForeignKey("transcript_chunks.id"), nullable=True, index=True)
    quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)  # For deduplication quality selection
    
    # RAGFlow tracking
    ragflow_uploaded: Mapped[bool] = mapped_column(Boolean, default=False)
    ragflow_document_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    # Relationships
    video: Mapped["Video"] = relationship("Video")


class Framework(Base):
    """Extracted storytelling patterns"""
    __tablename__ = "frameworks"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    kb_id: Mapped[str] = mapped_column(String(36), ForeignKey("knowledge_bases.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Framework details
    name: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)  # "hook", "structure", "technique", "style"
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    pattern: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON: detailed pattern structure
    
    # Examples
    examples: Mapped[str | None] = mapped_column(Text, nullable=True)           # JSON array: direct quotes from transcript
    example_video_ids: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array: ["video1", "video2"]
    example_chunks: Mapped[str | None] = mapped_column(Text, nullable=True)     # JSON array: chunk IDs
    
    # Usage tracking
    usage_count: Mapped[int] = mapped_column(Integer, default=1)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    # Relationships
    knowledge_base: Mapped["KnowledgeBase"] = relationship("KnowledgeBase", back_populates="frameworks")


class GeneratedScript(Base):
    """Generated content from knowledge bases"""
    __tablename__ = "generated_scripts"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    kb_id: Mapped[str] = mapped_column(String(36), ForeignKey("knowledge_bases.id"), nullable=False, index=True)
    
    # Content
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    topic: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Generation settings
    output_format: Mapped[str | None] = mapped_column(String(50), nullable=True)   # "single", "series", "long-form"
    frameworks_used: Mapped[str | None] = mapped_column(Text, nullable=True)       # JSON array: ["What If", "Analogy Ladder"]
    reading_level: Mapped[int | None] = mapped_column(Integer, nullable=True)      # 6-16 (grade level)
    target_length_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Sources
    source_video_ids: Mapped[str | None] = mapped_column(Text, nullable=True)      # JSON array: video IDs
    source_chunk_ids: Mapped[str | None] = mapped_column(Text, nullable=True)      # JSON array: chunk IDs (for attribution)
    
    # Metrics
    word_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_duration_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Cost tracking
    estimated_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Production
    audio_url: Mapped[str | None] = mapped_column(Text, nullable=True)             # TTS audio file URL
    audio_duration_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)
    created_by: Mapped[str | None] = mapped_column(String(64), nullable=True)      # Future: user_id
    
    # Relationships
    knowledge_base: Mapped["KnowledgeBase"] = relationship("KnowledgeBase", back_populates="generated_scripts")


class RateLimit(Base):
    """Rate limiting tracking for queries, downloads, and enumerations"""
    __tablename__ = "rate_limits"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Resource identification
    user_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)  # User identifier (future: auth system)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)   # 'query', 'download', 'enumeration', 'transcript'
    resource_key: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)  # URL hash or 'global'
    
    # Tracking
    count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    window_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    window_type: Mapped[str] = mapped_column(String(20), nullable=False)  # 'hour', 'day'
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class AdminQueue(Base):
    """Queue for admin requests that exceed rate limits"""
    __tablename__ = "admin_queue"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Request details
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    request_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'playlist', 'channel', 'video'
    request_url: Mapped[str] = mapped_column(Text, nullable=False)
    request_params: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON: max_items, kb_id, etc.
    
    # Queue status
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)  # 'pending', 'processing', 'completed', 'failed'
    priority: Mapped[int] = mapped_column(Integer, default=0)  # Higher = processed first
    
    # Processing
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    job_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("jobs.id"), nullable=True)  # Link to created job
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


# ============================================================================
# YOUTUBE PLAYLIST CURATION MODELS
# ============================================================================

class YtPlaylistSource(Base):
    """YouTube playlist or channel being monitored for selective download."""
    __tablename__ = "yt_playlist_sources"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_url: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)  # 'channel' or 'playlist'
    channel_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    channel_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    playlist_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    playlist_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    total_videos: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_refreshed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    
    # KB link
    kb_id: Mapped[str | None] = mapped_column(String(36), ForeignKey('knowledge_bases.id', ondelete='CASCADE'), nullable=True, index=True)
    
    # Auto-refresh config
    auto_refresh: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    refresh_interval_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=168)  # 7 days


class YtPlaylistItem(Base):
    """Individual video in a YouTube playlist with curation and processing status."""
    __tablename__ = "yt_playlist_items"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    playlist_source_id: Mapped[int] = mapped_column(Integer, ForeignKey('yt_playlist_sources.id', ondelete='CASCADE'), nullable=False, index=True)
    video_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    upload_date: Mapped[str | None] = mapped_column(String(8), nullable=True)  # YYYYMMDD format
    position_in_list: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Curation status
    status: Mapped[str] = mapped_column(String(20), nullable=False, default='discovered', index=True)
    in_kb: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    video_db_id: Mapped[str | None] = mapped_column(String(32), ForeignKey('videos.video_id', ondelete='SET NULL'), nullable=True, index=True)
    
    # Transcript tracking (fail-fast logic)
    has_transcript: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    transcript_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    transcript_status: Mapped[str] = mapped_column(String(20), nullable=False, default='pending', index=True)
    transcript_attempt_failed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    video_download_fallback: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    transcript_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Rejection tracking
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_new_upload: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    
    # Queue management
    queue_position: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    queue_status: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    queued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Processing status
    job_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    downloaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # Timestamps
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class YtDownloadQuota(Base):
    """Track daily download quota per user."""
    __tablename__ = "yt_download_quota"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)  # NULL = anonymous/default
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    videos_downloaded: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    videos_queued: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quota_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


# ============================================================================
# REWRITER INTEGRATION MODELS (Week 1 Day 2)
# ============================================================================

class ContentItem(Base):
    """Unified storage for KB-generated scripts and rewrites"""
    __tablename__ = "content_items"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # 'kb_script' or 'rewrite'
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # KB script fields
    kb_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("knowledge_bases.id"), nullable=True, index=True)
    frameworks_used: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array
    hook: Mapped[str | None] = mapped_column(Text, nullable=True)
    main_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    conclusion: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Rewrite fields
    style_used: Mapped[str | None] = mapped_column(String(200), nullable=True)  # 'Professional' or 'Custom: My Style #3'
    original_length: Mapped[int | None] = mapped_column(Integer, nullable=True)
    final_length: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_script_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("content_items.id"), nullable=True)
    
    # Generation metadata
    llm_used: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 'claude-sonnet-4.5', 'gpt-5.1', etc.
    prompt_used: Mapped[str | None] = mapped_column(Text, nullable=True)  # Final refined prompt
    cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    word_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # KB relationship
    in_kb: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    kb_added_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ragflow_document_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False, index=True)  # user_id for multi-tenant isolation


class UserStyle(Base):
    """Custom style templates created by users"""
    __tablename__ = "user_styles"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)  # For now: 'default'
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_template: Mapped[str] = mapped_column(Text, nullable=False)
    
    based_on_system_style: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 'Professional', 'Storytelling', etc.
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False)
    use_count: Mapped[int] = mapped_column(Integer, default=0)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class UserBlacklist(Base):
    """Custom blacklist terms added by users"""
    __tablename__ = "user_blacklist"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)  # For now: 'default'
    term: Mapped[str] = mapped_column(String(200), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class ContentIdeas(Base):
    """Post ideas for content repurposing (YouTube titles, hooks, thumbnails, etc.)"""
    __tablename__ = "content_ideas"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    content_item_id: Mapped[str] = mapped_column(String(36), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Generated ideas (JSON arrays)
    youtube_titles: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array of 3-5 titles
    curiosity_hooks: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array of 3-5 hooks
    thumbnail_concepts: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array of 3-5 concepts
    search_questions: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array of 3-5 questions
    viewer_problems: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array of 3-5 problems
    related_topics: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array of 3-5 topics
    
    # Generation metadata
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    llm_used: Mapped[str | None] = mapped_column(String(100), nullable=True)


# Indexes
Index("ix_videos_channel_updated", Video.channel_id, Video.updated_at)
Index("ix_kb_videos_kb", KBVideo.kb_id)
Index("ix_kb_videos_video", KBVideo.video_id)
Index("ix_transcript_chunks_video", TranscriptChunk.video_id)
Index("ix_transcript_chunks_hash", TranscriptChunk.chunk_hash)
Index("ix_transcript_chunks_duplicate", TranscriptChunk.duplicate_of)
Index("ix_frameworks_kb", Framework.kb_id)
Index("ix_frameworks_category", Framework.category)
Index("ix_frameworks_name", Framework.name)
Index("ix_generated_scripts_kb", GeneratedScript.kb_id)
Index("ix_generated_scripts_created", GeneratedScript.created_at.desc())
Index("ix_rate_limits_user", RateLimit.user_id, RateLimit.resource_type, RateLimit.window_start)
Index("ix_rate_limits_global", RateLimit.resource_type, RateLimit.resource_key, RateLimit.window_start)
Index("ix_admin_queue_status", AdminQueue.status, AdminQueue.created_at)
Index("ix_yt_playlist_sources_kb", YtPlaylistSource.kb_id)
Index("ix_yt_playlist_items_source", YtPlaylistItem.playlist_source_id)
Index("ix_yt_playlist_items_video", YtPlaylistItem.video_id)
Index("ix_yt_playlist_items_status", YtPlaylistItem.status)
Index("ix_yt_download_quota_user_date", YtDownloadQuota.user_id, YtDownloadQuota.date)

# Rewriter integration indexes
Index("ix_content_items_type_created", ContentItem.type, ContentItem.created_at.desc())
Index("ix_content_items_kb_created", ContentItem.kb_id, ContentItem.created_at.desc())
Index("ix_content_items_in_kb", ContentItem.in_kb)
Index("ix_content_items_source", ContentItem.source_script_id)
Index("ix_user_styles_user", UserStyle.user_id, UserStyle.use_count.desc())
Index("ix_user_blacklist_user_term", UserBlacklist.user_id, UserBlacklist.term)
Index("ix_content_ideas_content", ContentIdeas.content_item_id)
