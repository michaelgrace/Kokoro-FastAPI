"""SQLAlchemy models for YouTube playlist/channel curation."""
from datetime import datetime, date
from typing import Optional
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Date, UniqueConstraint
from sqlalchemy.orm import relationship
from api.database import Base


class YtPlaylistSource(Base):
    """A YouTube playlist or channel being curated for selective download."""
    __tablename__ = "yt_playlist_sources"
    
    id = Column(Integer, primary_key=True, index=True)
    source_url = Column(String(255), nullable=False, index=True)
    source_type = Column(String(20), nullable=False)  # 'channel' or 'playlist'
    channel_id = Column(String(64), nullable=True)
    channel_name = Column(String(256), nullable=True)
    playlist_id = Column(String(64), nullable=True)
    playlist_name = Column(String(256), nullable=True)
    total_videos = Column(Integer, nullable=True)
    last_refreshed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    
    # KB link
    kb_id = Column(String(36), ForeignKey('knowledge_bases.id', ondelete='CASCADE'), nullable=True, index=True)
    
    # Auto-refresh config
    auto_refresh = Column(Boolean, nullable=False, default=True)
    refresh_interval_hours = Column(Integer, nullable=False, default=168)  # 7 days
    
    # Relationships
    items = relationship("YtPlaylistItem", back_populates="playlist_source", cascade="all, delete-orphan")
    
    __table_args__ = (
        UniqueConstraint('kb_id', 'source_url', name='uq_yt_playlist_kb_source'),
    )


class YtPlaylistItem(Base):
    """Individual video in a YouTube playlist with curation and processing status."""
    __tablename__ = "yt_playlist_items"
    __table_args__ = (
        UniqueConstraint('playlist_source_id', 'video_id', name='uq_yt_playlist_source_video'),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    playlist_source_id = Column(Integer, ForeignKey('yt_playlist_sources.id', ondelete='CASCADE'), nullable=False, index=True)
    video_id = Column(String(32), nullable=False, index=True)
    title = Column(Text, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    upload_date = Column(String(8), nullable=True)  # YYYYMMDD format
    position_in_list = Column(Integer, nullable=True)
    
    # Curation status (replaces boolean flags)
    status = Column(String(20), nullable=False, default='discovered', index=True)
    # Status values: 'discovered', 'queued', 'processing', 'in_kb', 'rejected', 'failed'
    
    # Quick filters
    in_kb = Column(Boolean, nullable=False, default=False, index=True)
    
    # Link to videos table (after successful download)
    video_db_id = Column(String(32), ForeignKey('videos.video_id', ondelete='SET NULL'), nullable=True, index=True)
    
    # Transcript tracking (fail-fast logic)
    has_transcript = Column(Boolean, nullable=True)  # NULL = not checked yet
    transcript_type = Column(String(20), nullable=True)  # 'manual', 'auto', 'none'
    transcript_status = Column(String(20), nullable=False, default='pending', index=True)
    # transcript_status values: 'pending', 'available', 'unavailable', 'downloaded'
    transcript_attempt_failed = Column(Boolean, nullable=False, default=False)
    video_download_fallback = Column(Boolean, nullable=False, default=False)
    transcript_checked_at = Column(DateTime(timezone=True), nullable=True)
    
    # Rejection tracking (soft delete)
    rejected_at = Column(DateTime(timezone=True), nullable=True)
    rejected_reason = Column(String(255), nullable=True)
    
    # New upload detection
    is_new_upload = Column(Boolean, nullable=False, default=False, index=True)
    
    # Queue management
    queue_position = Column(Integer, nullable=True, index=True)
    queue_status = Column(String(20), nullable=True, index=True)
    # queue_status values: 'pending', 'processing', 'completed', 'failed'
    queued_at = Column(DateTime(timezone=True), nullable=True)
    
    # Processing status
    job_id = Column(String(64), nullable=True)  # Link to jobs table
    downloaded_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(String(255), nullable=True)
    
    # Timestamps
    discovered_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    playlist_source = relationship("YtPlaylistSource", back_populates="items")


class YtDownloadQuota(Base):
    """Track daily download quota per user."""
    __tablename__ = "yt_download_quota"
    __table_args__ = (
        UniqueConstraint('user_id', 'date', name='uq_yt_download_user_date'),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(64), nullable=True)  # NULL = anonymous/default
    date = Column(Date, nullable=False, index=True)
    videos_downloaded = Column(Integer, nullable=False, default=0)
    videos_queued = Column(Integer, nullable=False, default=0)
    quota_limit = Column(Integer, nullable=False, default=5)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
