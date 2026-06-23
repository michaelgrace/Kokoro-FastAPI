"""
YouTube Metadata Extractor with Transcript Availability Checking

This service extracts video lists from YouTube channels/playlists and checks
transcript availability WITHOUT downloading videos, to avoid rate limits and
wasted resources.

Key Features:
- Two-phase approach: fast playlist enumeration + selective metadata checks
- Rate limiting to avoid YouTube bans
- Graceful error handling
- Structured JSON output
"""

import json
import time
import logging
from typing import List, Dict, Optional, Literal
from dataclasses import dataclass, asdict
from datetime import datetime
from .ytdlp_service_client import YoutubeDL

logger = logging.getLogger(__name__)


@dataclass
class VideoMetadata:
    """Structured video metadata with transcript availability."""
    video_id: str
    title: str
    url: str
    duration_seconds: int
    duration_formatted: str
    upload_date: str  # YYYYMMDD format
    channel_name: str
    channel_id: str
    has_manual_transcript: bool
    has_auto_transcript: bool
    available_languages: List[str]
    transcript_recommendation: Literal["download", "skip", "check_manual"]
    checked_at: str  # ISO timestamp


class MetadataExtractor:
    """
    Extract YouTube video metadata with transcript availability checking.
    
    Usage:
        extractor = MetadataExtractor(
            rate_limit_delay=2.0,  # 2 seconds between video checks
            max_videos=100         # Limit for safety
        )
        
        results = extractor.extract_channel(
            "https://www.youtube.com/@ChannelName",
            check_transcripts=True
        )
    """
    
    def __init__(
        self,
        rate_limit_delay: float = 2.0,
        max_videos: Optional[int] = None,
        preferred_languages: List[str] = None
    ):
        """
        Initialize metadata extractor.
        
        Args:
            rate_limit_delay: Seconds to wait between video metadata checks (default: 2.0)
            max_videos: Maximum videos to process (None = unlimited, but be careful!)
            preferred_languages: Languages to check for transcripts (default: ['en'])
        """
        self.rate_limit_delay = rate_limit_delay
        self.max_videos = max_videos
        self.preferred_languages = preferred_languages or ['en']
        
        # yt-dlp options for fast playlist enumeration
        self.playlist_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': 'in_playlist',  # Fast mode - don't fetch full metadata
            'playlistend': max_videos,      # Limit playlist size
        }
        
        # yt-dlp options for detailed metadata checking
        self.metadata_opts = {
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,          # Never download videos
            'writesubtitles': False,        # Don't write subtitle files
            'listsubtitles': False,         # Don't list them either
            # Just get the info dict which includes subtitle metadata
        }
    
    def extract_channel(
        self,
        url: str,
        check_transcripts: bool = True
    ) -> List[VideoMetadata]:
        """
        Extract all videos from a YouTube channel or playlist.
        
        Args:
            url: Channel URL (e.g., https://www.youtube.com/@ChannelName)
                 or Playlist URL (e.g., https://www.youtube.com/playlist?list=...)
            check_transcripts: If True, check each video for transcript availability
                             If False, only return video list (faster but incomplete)
        
        Returns:
            List of VideoMetadata objects with transcript availability info
        """
        logger.info(f"🔍 Extracting videos from: {url}")
        
        # Phase 1: Fast playlist enumeration
        video_list = self._enumerate_playlist(url)
        logger.info(f"📋 Found {len(video_list)} videos in channel/playlist")
        
        if not check_transcripts:
            # Return basic info without transcript checking
            return [
                VideoMetadata(
                    video_id=v['id'],
                    title=v.get('title', 'Unknown'),
                    url=f"https://www.youtube.com/watch?v={v['id']}",
                    duration_seconds=int(v.get('duration', 0)),
                    duration_formatted=self._format_duration(int(v.get('duration', 0))),
                    upload_date=v.get('upload_date', ''),
                    channel_name=v.get('channel', 'Unknown'),
                    channel_id=v.get('channel_id', ''),
                    has_manual_transcript=False,
                    has_auto_transcript=False,
                    available_languages=[],
                    transcript_recommendation="check_manual",
                    checked_at=datetime.utcnow().isoformat()
                )
                for v in video_list
            ]
        
        # Phase 2: Detailed metadata checking with rate limiting
        results = []
        for idx, video in enumerate(video_list, 1):
            logger.info(f"🔎 Checking transcript availability [{idx}/{len(video_list)}]: {video['id']}")
            
            try:
                metadata = self._check_video_metadata(video)
                results.append(metadata)
                
                # Rate limiting - be a good citizen!
                if idx < len(video_list):  # Don't delay after last video
                    time.sleep(self.rate_limit_delay)
                    
            except Exception as e:
                logger.error(f"❌ Error checking {video['id']}: {e}")
                # Add placeholder with error info
                results.append(VideoMetadata(
                    video_id=video['id'],
                    title=video.get('title', 'Unknown'),
                    url=f"https://www.youtube.com/watch?v={video['id']}",
                    duration_seconds=int(video.get('duration', 0)),
                    duration_formatted=self._format_duration(int(video.get('duration', 0))),
                    upload_date=video.get('upload_date', ''),
                    channel_name=video.get('channel', 'Unknown'),
                    channel_id=video.get('channel_id', ''),
                    has_manual_transcript=False,
                    has_auto_transcript=False,
                    available_languages=[],
                    transcript_recommendation="skip",  # Skip on error
                    checked_at=datetime.utcnow().isoformat()
                ))
        
        logger.info(f"✅ Completed metadata extraction: {len(results)} videos processed")
        return results
    
    def _enumerate_playlist(self, url: str) -> List[Dict]:
        """
        Fast playlist/channel enumeration without full metadata.
        
        This is FAST because it uses --flat-playlist mode which only
        fetches the video list, not individual video metadata.
        """
        with YoutubeDL(self.playlist_opts) as ydl:
            info = ydl.extract_info(url, download=False)
        
        if not info:
            logger.warning(f"⚠️ No info extracted from URL: {url}")
            return []
        
        # Handle both playlists (has 'entries') and channels
        if 'entries' in info:
            videos = [e for e in info['entries'] if e is not None]
        else:
            # Single video
            videos = [info]
        
        logger.info(f"📊 Enumerated {len(videos)} videos (flat mode)")
        return videos
    
    def _check_video_metadata(self, video_basic_info: Dict) -> VideoMetadata:
        """
        Check detailed metadata for a single video, including transcript availability.
        
        This makes an API call per video, so it's rate-limited.
        """
        video_id = video_basic_info['id']
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        
        with YoutubeDL(self.metadata_opts) as ydl:
            info = ydl.extract_info(video_url, download=False)
        
        if not info:
            raise ValueError(f"Failed to extract metadata for {video_id}")
        
        # Extract subtitle availability
        manual_subs = info.get('subtitles', {})
        auto_subs = info.get('automatic_captions', {})
        
        # Check for preferred languages
        has_manual = any(lang in manual_subs for lang in self.preferred_languages)
        has_auto = any(lang in auto_subs for lang in self.preferred_languages)
        
        # Get all available languages
        all_languages = list(set(
            list(manual_subs.keys()) + list(auto_subs.keys())
        ))
        
        # Recommendation logic
        if has_manual:
            recommendation = "download"  # Manual transcripts are highest quality
        elif has_auto:
            recommendation = "download"  # Auto-generated is acceptable
        else:
            recommendation = "skip"      # No transcript - would need Whisper transcription
        
        return VideoMetadata(
            video_id=video_id,
            title=info.get('title', video_basic_info.get('title', 'Unknown')),
            url=video_url,
            duration_seconds=int(info.get('duration', 0)),
            duration_formatted=self._format_duration(int(info.get('duration', 0))),
            upload_date=info.get('upload_date', ''),
            channel_name=info.get('channel') or info.get('uploader', 'Unknown'),
            channel_id=info.get('channel_id', ''),
            has_manual_transcript=has_manual,
            has_auto_transcript=has_auto,
            available_languages=all_languages[:10],  # Limit to first 10 to avoid huge lists
            transcript_recommendation=recommendation,
            checked_at=datetime.utcnow().isoformat()
        )
    
    @staticmethod
    def _format_duration(seconds: int) -> str:
        """Format duration as HH:MM:SS or MM:SS."""
        if seconds < 0:
            return "00:00"
        
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"
    
    def export_json(self, results: List[VideoMetadata], filepath: str):
        """Export results to JSON file."""
        data = [asdict(r) for r in results]
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.info(f"💾 Exported {len(results)} videos to {filepath}")
    
    def filter_downloadable(self, results: List[VideoMetadata]) -> List[VideoMetadata]:
        """Filter to only videos with transcripts available."""
        downloadable = [
            r for r in results
            if r.transcript_recommendation == "download"
        ]
        logger.info(f"✅ {len(downloadable)}/{len(results)} videos have transcripts available")
        return downloadable
    
    def get_summary(self, results: List[VideoMetadata]) -> Dict:
        """Get summary statistics."""
        total = len(results)
        with_manual = sum(1 for r in results if r.has_manual_transcript)
        with_auto = sum(1 for r in results if r.has_auto_transcript and not r.has_manual_transcript)
        without = sum(1 for r in results if not r.has_manual_transcript and not r.has_auto_transcript)
        
        return {
            "total_videos": total,
            "with_manual_transcripts": with_manual,
            "with_auto_transcripts_only": with_auto,
            "without_transcripts": without,
            "downloadable": with_manual + with_auto,
            "requires_whisper": without,
            "download_recommended": sum(1 for r in results if r.transcript_recommendation == "download"),
            "skip_recommended": sum(1 for r in results if r.transcript_recommendation == "skip")
        }


# CLI usage example
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python metadata_extractor.py <channel_or_playlist_url> [max_videos]")
        print("Example: python metadata_extractor.py https://www.youtube.com/@ChannelName 10")
        sys.exit(1)
    
    url = sys.argv[1]
    max_videos = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Extract metadata
    extractor = MetadataExtractor(
        rate_limit_delay=2.0,  # 2 seconds between checks
        max_videos=max_videos,
        preferred_languages=['en']
    )
    
    results = extractor.extract_channel(url, check_transcripts=True)
    
    # Print summary
    summary = extractor.get_summary(results)
    print("\n" + "="*60)
    print("EXTRACTION SUMMARY")
    print("="*60)
    for key, value in summary.items():
        print(f"{key.replace('_', ' ').title()}: {value}")
    
    # Export results
    output_file = f"metadata_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    extractor.export_json(results, output_file)
    print(f"\n📄 Full results exported to: {output_file}")
    
    # Show downloadable videos
    downloadable = extractor.filter_downloadable(results)
    print(f"\n✅ RECOMMENDED FOR DOWNLOAD ({len(downloadable)} videos):")
    for v in downloadable[:5]:  # Show first 5
        transcript_type = "Manual" if v.has_manual_transcript else "Auto"
        print(f"  - {v.title[:60]}... [{transcript_type}] ({v.duration_formatted})")
    
    if len(downloadable) > 5:
        print(f"  ... and {len(downloadable) - 5} more")
