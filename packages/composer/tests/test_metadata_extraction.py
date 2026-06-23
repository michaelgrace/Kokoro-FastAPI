#!/usr/bin/env python3
"""
Quick test script for YouTube metadata extraction with transcript checking.
"""

from yt_dlp import YoutubeDL
import json
import time
import sys

def test_channel_extraction(channel_url, max_videos=3):
    """Test channel extraction with transcript availability checking."""
    
    # Phase 1: Fast playlist enumeration
    print('=== PHASE 1: Enumerating channel videos ===')
    playlist_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': 'in_playlist',
        'playlistend': max_videos
    }
    
    with YoutubeDL(playlist_opts) as ydl:
        info = ydl.extract_info(channel_url, download=False)
    
    videos = [e for e in info['entries'] if e is not None]
    print(f'Found {len(videos)} videos\n')
    
    # Phase 2: Check transcript availability (with rate limiting)
    print('=== PHASE 2: Checking transcript availability ===')
    metadata_opts = {'quiet': True, 'no_warnings': True, 'skip_download': True}
    results = []
    
    for idx, video in enumerate(videos, 1):
        print(f'[{idx}/{len(videos)}] Checking {video["id"]}...')
        
        video_url = f'https://www.youtube.com/watch?v={video["id"]}'
        with YoutubeDL(metadata_opts) as ydl:
            detailed_info = ydl.extract_info(video_url, download=False)
        
        manual_subs = detailed_info.get('subtitles', {})
        auto_subs = detailed_info.get('automatic_captions', {})
        
        result = {
            'video_id': video['id'],
            'title': detailed_info['title'],
            'duration_seconds': detailed_info['duration'],
            'duration_formatted': f"{detailed_info['duration']//60}:{detailed_info['duration']%60:02d}",
            'channel': detailed_info.get('channel'),
            'upload_date': detailed_info.get('upload_date'),
            'has_manual_en': 'en' in manual_subs,
            'has_auto_en': 'en' in auto_subs,
            'recommendation': 'download' if ('en' in manual_subs or 'en' in auto_subs) else 'skip'
        }
        
        results.append(result)
        
        # Rate limiting - be nice to YouTube!
        if idx < len(videos):
            time.sleep(1.5)
    
    # Summary
    print('\n=== SUMMARY ===')
    downloadable = [r for r in results if r['recommendation'] == 'download']
    print(f'Total videos: {len(results)}')
    print(f'Downloadable (has transcript): {len(downloadable)}')
    print(f'Skip (no transcript): {len(results) - len(downloadable)}')
    
    print('\n=== RESULTS ===')
    print(json.dumps(results, indent=2))
    
    return results

if __name__ == '__main__':
    channel_url = sys.argv[1] if len(sys.argv) > 1 else 'https://www.youtube.com/@QuantumLabsChannel'
    max_videos = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    
    test_channel_extraction(channel_url, max_videos)
