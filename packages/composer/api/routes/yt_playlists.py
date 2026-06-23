"""
YouTube Playlist Management API Routes

Endpoints for managing YouTube channel/playlist enumeration,
download queue, and curation workflow.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, distinct
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from api.db import get_session
from api.models import Video, KBVideo, YtPlaylistItem, YtPlaylistSource

router = APIRouter(prefix="/yt-playlists", tags=["YouTube Playlists"])


@router.get("/channels")
def list_channels(
    kb_id: Optional[str] = Query(None, description="Filter by Knowledge Base ID"),
    db: Session = Depends(get_session)
):
    """
    Get list of YouTube channels with video counts.
    
    When kb_id provided: Returns channels that have videos in that KB
    When kb_id not provided: Returns all channels in the system
    
    Response includes:
    - channel_id: YouTube channel ID (UCxxxxxxxxx)
    - channel_name: Human-readable channel name
    - video_count: Number of videos from this channel
    - in_kb_count: Number of videos in the specified KB (only when kb_id provided)
    - last_updated: Last time channel was enumerated (from yt_playlist_sources)
    """
    
    if kb_id:
        # Get channels with videos in the specified KB
        query = (
            select(
                Video.channel_id,
                Video.channel_name,
                func.count(Video.video_id).label('video_count')
            )
            .join(KBVideo, Video.video_id == KBVideo.video_id)
            .where(
                KBVideo.kb_id == kb_id,
                Video.channel_id.isnot(None)  # Only YouTube videos
            )
            .group_by(Video.channel_id, Video.channel_name)
            .order_by(func.count(Video.video_id).desc())
        )
        
        results = db.execute(query).all()
        
        channels = []
        for channel_id, channel_name, video_count in results:
            # Get last_updated from yt_playlist_sources
            source = db.execute(
                select(YtPlaylistSource.last_updated_at)
                .where(YtPlaylistSource.channel_id == channel_id)
            ).scalar_one_or_none()
            
            channels.append({
                'channel_id': channel_id,
                'channel_name': channel_name or 'Unknown Channel',
                'video_count': video_count,
                'last_updated': source.isoformat() if source else None
            })
        
        return channels
    
    else:
        # Get all channels in the system (no KB filter)
        query = (
            select(
                Video.channel_id,
                Video.channel_name,
                func.count(Video.video_id).label('video_count')
            )
            .where(Video.channel_id.isnot(None))  # Only YouTube videos
            .group_by(Video.channel_id, Video.channel_name)
            .order_by(func.count(Video.video_id).desc())
        )
        
        results = db.execute(query).all()
        
        channels = []
        for channel_id, channel_name, video_count in results:
            # Get last_updated from yt_playlist_sources
            source = db.execute(
                select(YtPlaylistSource.last_updated_at)
                .where(YtPlaylistSource.channel_id == channel_id)
            ).scalar_one_or_none()
            
            channels.append({
                'channel_id': channel_id,
                'channel_name': channel_name or 'Unknown Channel',
                'video_count': video_count,
                'last_updated': source.isoformat() if source else None
            })
        
        return channels
