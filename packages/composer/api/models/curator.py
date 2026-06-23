"""SQLAlchemy models for curator functionality."""
from datetime import datetime, date
from typing import Optional
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Date, UniqueConstraint
from sqlalchemy.orm import relationship
from api.database import Base


class CuratorList(Base):
    """A playlist or channel being curated for selective download."""
    __tablename__ = "curator_lists"
    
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
    
    # Relationships
    items = relationship("CuratorListItem", back_populates="curator_list", cascade="all, delete-orphan")


class CuratorListItem(Base):
    """Individual video in a curator list with curation status."""
    __tablename__ = "curator_list_items"
    __table_args__ = (
        UniqueConstraint('curator_list_id', 'video_id', name='uq_curator_list_video'),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    curator_list_id = Column(Integer, ForeignKey('curator_lists.id', ondelete='CASCADE'), nullable=False, index=True)
    video_id = Column(String(32), nullable=False, index=True)
    title = Column(Text, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    upload_date = Column(String(8), nullable=True)
    position_in_list = Column(Integer, nullable=True)
    
    # Curation status
    already_downloaded = Column(Boolean, nullable=False, default=False)
    has_transcript = Column(Boolean, nullable=True)  # NULL = not checked yet
    transcript_type = Column(String(20), nullable=True)  # 'manual', 'auto', 'none'
    user_selected = Column(Boolean, nullable=False, default=False, index=True)
    user_excluded = Column(Boolean, nullable=False, default=False)
    
    # Processing status
    queued_for_download = Column(Boolean, nullable=False, default=False)
    job_id = Column(String(64), nullable=True)  # Link to jobs table
    downloaded_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(String(255), nullable=True)
    
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    
    # Relationships
    curator_list = relationship("CuratorList", back_populates="items")


class DailyDownloadQuota(Base):
    """Track daily download quota per user."""
    __tablename__ = "daily_download_quota"
    __table_args__ = (
        UniqueConstraint('user_id', 'date', name='uq_user_date_quota'),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(64), nullable=True)  # NULL = anonymous/default
    date = Column(Date, nullable=False, index=True)
    videos_downloaded = Column(Integer, nullable=False, default=0)
    quota_limit = Column(Integer, nullable=False, default=5)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
