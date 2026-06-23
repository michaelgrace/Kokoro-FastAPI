"""
API Endpoint: Check transcript availability for YouTube channels/playlists

POST /check-transcripts
{
    "url": "https://www.youtube.com/@ChannelName",
    "max_videos": 10,
    "preferred_languages": ["en"]
}

Returns:
{
    "summary": {
        "total_videos": 10,
        "downloadable": 8,
        "requires_whisper": 2
    },
    "videos": [
        {
            "video_id": "...",
            "title": "...",
            "has_transcript": true,
            "recommendation": "download"
        },
        ...
    ]
}
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional
import logging
from api.services.ytdlp_service_client import YoutubeDL
import time

router = APIRouter(prefix="/transcripts", tags=["transcripts"])
logger = logging.getLogger(__name__)


class TranscriptCheckRequest(BaseModel):
    url: str = Field(..., description="YouTube channel or playlist URL")
    max_videos: Optional[int] = Field(50, description="Maximum videos to check (default: 50)")
    preferred_languages: Optional[List[str]] = Field(["en"], description="Preferred transcript languages")
    rate_limit_delay: Optional[float] = Field(1.5, description="Seconds to wait between video checks")


class VideoTranscriptInfo(BaseModel):
    video_id: str
    title: str
    url: str
    duration_seconds: int
    duration_formatted: str
    upload_date: str
    channel_name: str
    has_manual_transcript: bool
    has_auto_transcript: bool
    recommendation: str  # "download", "skip", "whisper_required"


class TranscriptCheckResponse(BaseModel):
    summary: dict
    videos: List[VideoTranscriptInfo]


@router.post("/check", response_model=TranscriptCheckResponse)
async def check_transcript_availability(request: TranscriptCheckRequest):
    """
    Check transcript availability for all videos in a YouTube channel or playlist.
    
    This endpoint:
    1. Enumerates all videos in the channel/playlist (fast)
    2. Checks each video for transcript availability (rate-limited)
    3. Returns structured data about which videos have transcripts
    
    Use this BEFORE downloading videos to avoid wasting resources on videos
    that would require Whisper transcription.
    """
    try:
        logger.info(f"🔍 Checking transcripts for: {request.url} (max: {request.max_videos})")
        
        # Phase 1: Fast enumeration
        videos = _enumerate_playlist(request.url, request.max_videos)
        logger.info(f"📋 Found {len(videos)} videos")
        
        # Phase 2: Check each video (with rate limiting)
        results = []
        for idx, video in enumerate(videos, 1):
            logger.info(f"🔎 Checking [{idx}/{len(videos)}]: {video['id']}")
            
            try:
                metadata = _check_video_transcript(video, request.preferred_languages)
                results.append(metadata)
                
                # Rate limiting
                if idx < len(videos):
                    time.sleep(request.rate_limit_delay)
                    
            except Exception as e:
                logger.error(f"❌ Error checking {video['id']}: {e}")
                # Add placeholder for failed check
                results.append(VideoTranscriptInfo(
                    video_id=video['id'],
                    title=video.get('title', 'Unknown'),
                    url=f"https://www.youtube.com/watch?v={video['id']}",
                    duration_seconds=int(video.get('duration', 0)),
                    duration_formatted=_format_duration(int(video.get('duration', 0))),
                    upload_date=video.get('upload_date', ''),
                    channel_name=video.get('channel', 'Unknown'),
                    has_manual_transcript=False,
                    has_auto_transcript=False,
                    recommendation="skip"
                ))
        
        # Generate summary
        summary = {
            "total_videos": len(results),
            "downloadable": sum(1 for r in results if r.recommendation == "download"),
            "requires_whisper": sum(1 for r in results if r.recommendation == "whisper_required"),
            "skipped": sum(1 for r in results if r.recommendation == "skip"),
            "with_manual_transcripts": sum(1 for r in results if r.has_manual_transcript),
            "with_auto_transcripts": sum(1 for r in results if r.has_auto_transcript and not r.has_manual_transcript)
        }
        
        logger.info(f"✅ Completed: {summary['downloadable']}/{summary['total_videos']} downloadable")
        
        return TranscriptCheckResponse(summary=summary, videos=results)
        
    except Exception as e:
        logger.error(f"❌ Transcript check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def _enumerate_playlist(url: str, max_videos: int) -> List[dict]:
    """Fast playlist enumeration without full metadata."""
    opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': 'in_playlist',
        'playlistend': max_videos
    }
    
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    
    if not info:
        return []
    
    if 'entries' in info:
        return [e for e in info['entries'] if e is not None]
    else:
        return [info]


def _check_video_transcript(video_basic_info: dict, preferred_languages: List[str]) -> VideoTranscriptInfo:
    """Check detailed transcript availability for a single video."""
    video_id = video_basic_info['id']
    video_url = f"https://www.youtube.com/watch?v={video_id}"
    
    opts = {'quiet': True, 'no_warnings': True, 'skip_download': True}
    
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(video_url, download=False)
    
    manual_subs = info.get('subtitles', {})
    auto_subs = info.get('automatic_captions', {})
    
    has_manual = any(lang in manual_subs for lang in preferred_languages)
    has_auto = any(lang in auto_subs for lang in preferred_languages)
    
    # Recommendation logic
    if has_manual or has_auto:
        recommendation = "download"
    else:
        recommendation = "whisper_required"  # Would need Whisper transcription
    
    return VideoTranscriptInfo(
        video_id=video_id,
        title=info.get('title', video_basic_info.get('title', 'Unknown')),
        url=video_url,
        duration_seconds=int(info.get('duration', 0)),
        duration_formatted=_format_duration(int(info.get('duration', 0))),
        upload_date=info.get('upload_date', ''),
        channel_name=info.get('channel') or info.get('uploader', 'Unknown'),
        has_manual_transcript=has_manual,
        has_auto_transcript=has_auto,
        recommendation=recommendation
    )


def _format_duration(seconds: int) -> str:
    """Format duration as MM:SS or HH:MM:SS."""
    if seconds < 0:
        return "00:00"
    
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes:02d}:{secs:02d}"
