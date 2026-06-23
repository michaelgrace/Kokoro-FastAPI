from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from .models import JobStatus, JobType, SubtitleKind

class JobCreate(BaseModel):
    url: str = Field(..., description="Video / playlist / channel URL")
    job_type: Literal["video", "playlist", "channel"]
    kb_id: Optional[str] = Field(None, description="Knowledge Base ID to link videos to")
    max_items: Optional[int] = None
    enrichment_enabled: Optional[bool] = None

class JobRead(BaseModel):
    id: str
    job_type: JobType
    input_url: str
    kb_id: str | None
    status: JobStatus
    items_discovered: int
    items_processed: int
    items_skipped: int
    requested_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    error_message: str | None
    max_items: int | None
    enrichment_enabled: bool | None

    class Config:
        from_attributes = True

class VideoRead(BaseModel):
    video_id: str
    channel_id: str | None
    channel_name: str | None = None
    title: str | None
    transcript_text_enriched: str | None
    transcript_text_clean: str | None
    selected_sub_kind: SubtitleKind | None
    language: str
    duplicate_group: str | None = None
    # Subtitle availability
    has_subtitles: bool | None = None
    srt_path: str | None = None
    srt_kind: str | None = None
    srt_generated: bool | None = None
    # Processing metadata (new)
    source_format: str | None = None
    had_punctuation: bool | None = None
    gpt_enhanced: bool | None = None
    processing_time_ms: int | None = None
    format_priority: int | None = None
    # Cost tracking
    estimated_tokens: int | None = None
    estimated_cost_usd: float | None = None
    actual_tokens_used: int | None = None
    # Timestamps and duration
    first_ingested_at: datetime | None = None
    duration_seconds: int | None = None

    class Config:
        from_attributes = True

class VideoListResponse(BaseModel):
    items: list[VideoRead]
    total: int

class SearchResponse(BaseModel):
    query: str
    results: list[VideoRead]


# ============================================================================
# COMPOSER SCHEMAS (Phase 1 - Database Foundation)
# ============================================================================

# Knowledge Base Schemas
class KnowledgeBaseCreate(BaseModel):
    name: str = Field(..., description="Unique identifier name (slug)")
    display_name: str = Field(..., description="Human-readable display name")
    description: str | None = Field(None, description="KB description")
    ragflow_dataset_id: str | None = Field(None, description="Existing RAGFlow dataset ID (if already created)")

class KnowledgeBaseUpdate(BaseModel):
    name: str | None = None  # Can update name to sync with RAGFlow
    display_name: str | None = None
    description: str | None = None

class KnowledgeBaseRead(BaseModel):
    id: str
    name: str
    display_name: str
    description: str | None
    ragflow_dataset_id: str | None
    ragflow_chat_id: str | None  # For RAGFlow Chat API (Explore Ideas mode)
    total_videos: int
    total_chunks: int
    total_frameworks: int
    created_at: datetime
    updated_at: datetime
    created_by: str | None

    class Config:
        from_attributes = True

class KnowledgeBaseListResponse(BaseModel):
    items: list[KnowledgeBaseRead]
    total: int


# KB Video Schemas
class KBVideoCreate(BaseModel):
    video_id: str = Field(..., description="Video ID to add to KB")

class KBVideoRead(BaseModel):
    kb_id: str
    video_id: str
    added_at: datetime
    frameworks_extracted: bool
    chunks_uploaded: bool

    class Config:
        from_attributes = True

class VideoWithKBInfo(VideoRead):
    """Extended VideoRead that includes KB relationship metadata and YT playlist status"""
    added_at: datetime | None = None  # When video was added to KB
    # YT playlist status fields (for UI badges)
    yt_status: str | None = None  # discovered, queued, failed, rejected, in_kb
    yt_queue_position: int | None = None
    yt_failed_reason: str | None = None
    yt_transcript_status: str | None = None  # pending, available, unavailable, downloaded
    
    class Config:
        from_attributes = True

class VideoWithPlaylistStatus(VideoRead):
    """Extended VideoRead that includes YT playlist status for UI badges"""
    yt_status: str | None = None  # discovered, queued, failed, rejected, in_kb
    yt_queue_position: int | None = None
    yt_failed_reason: str | None = None
    yt_transcript_status: str | None = None  # pending, available, unavailable, downloaded
    
    class Config:
        from_attributes = True


# Transcript Chunk Schemas
class TranscriptChunkRead(BaseModel):
    id: str
    video_id: str
    text: str
    chunk_hash: str
    start_time: float | None
    end_time: float | None
    confidence: float | None
    word_count: int | None
    has_punctuation: bool
    duplicate_of: str | None
    quality_score: float | None
    ragflow_uploaded: bool
    ragflow_document_id: str | None
    created_at: datetime

    class Config:
        from_attributes = True

class TranscriptChunkListResponse(BaseModel):
    items: list[TranscriptChunkRead]
    total: int


# Framework Schemas
class FrameworkRead(BaseModel):
    id: str
    kb_id: str
    name: str
    category: str | None
    description: str | None
    pattern: str | None
    example_video_ids: str | None
    example_chunks: str | None
    usage_count: int
    last_used_at: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True

class FrameworkListResponse(BaseModel):
    items: list[FrameworkRead]
    total: int


# Generated Script Schemas
class GeneratedScriptCreate(BaseModel):
    kb_id: str
    topic: str = Field(..., description="Content topic/prompt")
    title: str | None = Field(None, description="Script title (auto-generated if not provided)")
    output_format: str = Field("single", description="single, series, long-form")
    frameworks_used: list[str] = Field(default_factory=list, description="Framework names to apply")
    reading_level: int = Field(8, ge=6, le=16, description="Target grade level (6-16)")
    target_length_minutes: int = Field(10, ge=1, le=60, description="Target script length in minutes")

class GeneratedScriptRead(BaseModel):
    id: str
    kb_id: str
    title: str
    topic: str
    content: str
    output_format: str | None
    frameworks_used: str | None
    reading_level: int | None
    target_length_minutes: int | None
    source_video_ids: str | None
    source_chunk_ids: str | None
    word_count: int | None
    estimated_duration_sec: int | None
    estimated_cost_usd: float | None
    actual_cost_usd: float | None
    tokens_used: int | None
    audio_url: str | None
    audio_duration_sec: int | None
    created_at: datetime
    created_by: str | None

    class Config:
        from_attributes = True

class GeneratedScriptListResponse(BaseModel):
    items: list[GeneratedScriptRead]
    total: int


# Content Generation Schemas (Phase 6)
class ContentGenerationRequest(BaseModel):
    topic: str = Field(..., description="Topic/theme for the script", min_length=3)
    target_length: int = Field(500, description="Target word count", ge=100, le=2000)
    tone: str = Field("inspirational", description="Tone: inspirational, educational, conversational, etc.")
    framework_ids: list[str] | None = Field(None, description="Optional specific framework IDs to apply")
    model: str = Field("gpt-4o-mini", description="OpenAI model to use")


class ContentGenerationResponse(BaseModel):
    script_id: str
    status: str
    script_data: dict | None = None
    metadata: dict | None = None
    error: str | None = None
