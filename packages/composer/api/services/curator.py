"""Service for curating YouTube playlists/channels before download."""
import time
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Tuple
from .ytdlp_service_client import YoutubeDL
from sqlalchemy.orm import Session
from sqlalchemy import func

from api.models.curator import CuratorList, CuratorListItem, DailyDownloadQuota
from api.models.video import Video


class CuratorService:
    """Service for managing video curation and quota-limited downloads."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def enumerate_source(self, source_url: str, max_videos: Optional[int] = None) -> CuratorList:
        """
        Enumerate all videos from a YouTube playlist/channel (Phase 1 - FAST).
        
        This uses --flat-playlist which is safe and fast (1 request regardless of size).
        Checks against existing videos table to flag duplicates.
        
        Args:
            source_url: YouTube channel or playlist URL
            max_videos: Optional limit on number of videos to enumerate
            
        Returns:
            CuratorList with all items populated (already_downloaded flags set)
        """
        # Check if list already exists
        existing_list = self.db.query(CuratorList).filter(
            CuratorList.source_url == source_url
        ).first()
        
        if existing_list:
            # Refresh the list
            return self._refresh_curator_list(existing_list, max_videos)
        
        # Create new list
        curator_list = CuratorList(source_url=source_url)
        
        # Phase 1: Fast enumeration using --flat-playlist
        opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': 'in_playlist',
            'skip_download': True,
        }
        
        if max_videos:
            opts['playlistend'] = max_videos
        
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(source_url, download=False)
            
            # Determine source type
            if 'entries' in info:
                curator_list.source_type = 'playlist' if 'playlist' in source_url else 'channel'
                curator_list.channel_name = info.get('uploader') or info.get('channel')
                curator_list.channel_id = info.get('channel_id') or info.get('uploader_id')
                curator_list.playlist_name = info.get('title')
                curator_list.playlist_id = info.get('id')
                
                videos = list(info['entries'])
                curator_list.total_videos = len(videos)
            else:
                # Single video
                curator_list.source_type = 'video'
                curator_list.total_videos = 1
                videos = [info]
        
        # Save curator list
        self.db.add(curator_list)
        self.db.flush()
        
        # Get all existing video IDs from database (for duplicate detection)
        existing_video_ids = {
            v.video_id for v in self.db.query(Video.video_id).all()
        }
        
        # Create curator list items
        for idx, video in enumerate(videos, 1):
            if not video:
                continue
            
            video_id = video.get('id') or video.get('url', '').split('v=')[-1]
            
            item = CuratorListItem(
                curator_list_id=curator_list.id,
                video_id=video_id,
                title=video.get('title'),
                duration_seconds=video.get('duration'),
                upload_date=video.get('upload_date'),
                position_in_list=idx,
                already_downloaded=(video_id in existing_video_ids),
                has_transcript=None,  # Not checked yet
                transcript_type=None
            )
            self.db.add(item)
        
        curator_list.last_refreshed_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(curator_list)
        
        return curator_list
    
    def check_transcripts(
        self,
        curator_list_id: int,
        video_ids: Optional[List[str]] = None,
        rate_limit_delay: float = 1.5
    ) -> Dict[str, any]:
        """
        Check transcript availability for selected videos (Phase 2 - SELECTIVE).
        
        Only checks videos that user has selected or wants to check.
        Uses rate limiting to avoid YouTube detection.
        
        Args:
            curator_list_id: ID of curator list
            video_ids: Optional list of specific video IDs to check (None = check all unselected)
            rate_limit_delay: Delay between checks in seconds
            
        Returns:
            Summary dict with checked count and results
        """
        curator_list = self.db.query(CuratorList).filter(
            CuratorList.id == curator_list_id
        ).first()
        
        if not curator_list:
            raise ValueError(f"Curator list {curator_list_id} not found")
        
        # Determine which items to check
        query = self.db.query(CuratorListItem).filter(
            CuratorListItem.curator_list_id == curator_list_id,
            CuratorListItem.has_transcript.is_(None)  # Not checked yet
        )
        
        if video_ids:
            query = query.filter(CuratorListItem.video_id.in_(video_ids))
        
        items_to_check = query.all()
        
        checked_count = 0
        results = []
        
        opts = {
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
        }
        
        with YoutubeDL(opts) as ydl:
            for item in items_to_check:
                try:
                    video_url = f"https://www.youtube.com/watch?v={item.video_id}"
                    info = ydl.extract_info(video_url, download=False)
                    
                    manual_subs = info.get('subtitles', {})
                    auto_subs = info.get('automatic_captions', {})
                    
                    has_manual_en = 'en' in manual_subs
                    has_auto_en = 'en' in auto_subs
                    
                    item.has_transcript = has_manual_en or has_auto_en
                    
                    if has_manual_en:
                        item.transcript_type = 'manual'
                    elif has_auto_en:
                        item.transcript_type = 'auto'
                    else:
                        item.transcript_type = 'none'
                    
                    results.append({
                        'video_id': item.video_id,
                        'title': item.title,
                        'has_transcript': item.has_transcript,
                        'transcript_type': item.transcript_type
                    })
                    
                    checked_count += 1
                    
                    # Rate limiting
                    if rate_limit_delay > 0:
                        time.sleep(rate_limit_delay)
                        
                except Exception as e:
                    item.error_message = str(e)[:255]
                    results.append({
                        'video_id': item.video_id,
                        'title': item.title,
                        'error': str(e)
                    })
        
        self.db.commit()
        
        return {
            'curator_list_id': curator_list_id,
            'checked_count': checked_count,
            'results': results
        }
    
    def get_daily_quota_status(self, user_id: Optional[str] = None) -> Tuple[int, int]:
        """
        Get current daily download quota status.
        
        Returns:
            Tuple of (videos_downloaded_today, quota_limit)
        """
        today = date.today()
        
        quota = self.db.query(DailyDownloadQuota).filter(
            DailyDownloadQuota.user_id == user_id,
            DailyDownloadQuota.date == today
        ).first()
        
        if not quota:
            # Create new quota entry for today
            quota = DailyDownloadQuota(
                user_id=user_id,
                date=today,
                videos_downloaded=0,
                quota_limit=5
            )
            self.db.add(quota)
            self.db.commit()
        
        return (quota.videos_downloaded, quota.quota_limit)
    
    def queue_selected_videos(
        self,
        curator_list_id: int,
        video_ids: List[str],
        user_id: Optional[str] = None,
        spread_hours: int = 8
    ) -> Dict[str, any]:
        """
        Queue selected videos for download with rate limiting (Phase 3 - DRIP PROCESS).
        
        Spreads downloads over specified hours to avoid burst traffic.
        Enforces daily quota limits.
        
        Args:
            curator_list_id: ID of curator list
            video_ids: List of video IDs to queue
            user_id: Optional user ID for quota tracking
            spread_hours: Hours to spread downloads over (default 8 = business hours)
            
        Returns:
            Dict with queue status and scheduled times
        """
        # Check daily quota
        videos_downloaded, quota_limit = self.get_daily_quota_status(user_id)
        remaining_quota = quota_limit - videos_downloaded
        
        if len(video_ids) > remaining_quota:
            raise ValueError(
                f"Daily quota exceeded. Requested: {len(video_ids)}, "
                f"Remaining: {remaining_quota}/{quota_limit}"
            )
        
        # Get curator list items
        items = self.db.query(CuratorListItem).filter(
            CuratorListItem.curator_list_id == curator_list_id,
            CuratorListItem.video_id.in_(video_ids)
        ).all()
        
        if len(items) != len(video_ids):
            raise ValueError("Some video IDs not found in curator list")
        
        # Calculate time intervals
        total_minutes = spread_hours * 60
        interval_minutes = total_minutes / len(video_ids) if len(video_ids) > 1 else 0
        
        scheduled_jobs = []
        current_time = datetime.utcnow()
        
        for idx, item in enumerate(items):
            # Calculate scheduled time (spread evenly)
            scheduled_at = current_time + timedelta(minutes=idx * interval_minutes)
            
            # Mark as user selected and queued
            item.user_selected = True
            item.queued_for_download = True
            
            scheduled_jobs.append({
                'video_id': item.video_id,
                'title': item.title,
                'scheduled_at': scheduled_at.isoformat(),
                'position': idx + 1,
                'total': len(items)
            })
        
        # Update quota
        today = date.today()
        quota = self.db.query(DailyDownloadQuota).filter(
            DailyDownloadQuota.user_id == user_id,
            DailyDownloadQuota.date == today
        ).first()
        
        quota.videos_downloaded += len(video_ids)
        
        self.db.commit()
        
        return {
            'curator_list_id': curator_list_id,
            'queued_count': len(scheduled_jobs),
            'scheduled_jobs': scheduled_jobs,
            'quota_used': quota.videos_downloaded,
            'quota_limit': quota.quota_limit,
            'spread_over_hours': spread_hours
        }
    
    def get_curator_list_summary(self, curator_list_id: int) -> Dict[str, any]:
        """
        Get summary of curator list with statistics.
        
        Returns detailed breakdown for UI display.
        """
        curator_list = self.db.query(CuratorList).filter(
            CuratorList.id == curator_list_id
        ).first()
        
        if not curator_list:
            raise ValueError(f"Curator list {curator_list_id} not found")
        
        items = curator_list.items
        
        # Calculate statistics
        total = len(items)
        already_downloaded = sum(1 for i in items if i.already_downloaded)
        has_transcript = sum(1 for i in items if i.has_transcript is True)
        no_transcript = sum(1 for i in items if i.has_transcript is False)
        not_checked = sum(1 for i in items if i.has_transcript is None)
        user_selected = sum(1 for i in items if i.user_selected)
        queued = sum(1 for i in items if i.queued_for_download)
        
        # Prioritize videos with manual transcripts
        manual_transcripts = [i for i in items if i.transcript_type == 'manual']
        auto_transcripts = [i for i in items if i.transcript_type == 'auto']
        
        return {
            'id': curator_list.id,
            'source_url': curator_list.source_url,
            'source_type': curator_list.source_type,
            'channel_name': curator_list.channel_name,
            'playlist_name': curator_list.playlist_name,
            'total_videos': total,
            'already_downloaded': already_downloaded,
            'has_transcript': has_transcript,
            'no_transcript': no_transcript,
            'not_checked': not_checked,
            'user_selected': user_selected,
            'queued': queued,
            'manual_transcripts_count': len(manual_transcripts),
            'auto_transcripts_count': len(auto_transcripts),
            'available_for_download': has_transcript - already_downloaded,
            'last_refreshed_at': curator_list.last_refreshed_at.isoformat() if curator_list.last_refreshed_at else None,
            'created_at': curator_list.created_at.isoformat()
        }
    
    def _refresh_curator_list(self, curator_list: CuratorList, max_videos: Optional[int]) -> CuratorList:
        """Refresh existing curator list with new videos."""
        # This would re-enumerate and check for new videos
        # For MVP, just return existing list
        return curator_list
