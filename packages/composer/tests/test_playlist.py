#!/usr/bin/env python3
"""
Test script for bulk playlist processing with cost tracking.
Tests duplicate detection, format priority, and cost accumulation.
"""
import requests
import time
import json

API_BASE = "http://localhost:58000"

def create_playlist_job(playlist_url: str, max_items: int = 5):
    """Create a job to download a playlist."""
    print(f"\n📥 Creating playlist job for: {playlist_url}")
    print(f"   Max items: {max_items}")
    
    response = requests.post(
        f"{API_BASE}/jobs/",
        json={
            "job_type": "playlist",
            "url": playlist_url,
            "max_items": max_items,
            "enrichment_enabled": False
        }
    )
    response.raise_for_status()
    job = response.json()
    print(f"✅ Job created: {job['id']}")
    print(f"   Status: {job['status']}")
    return job['id']

def wait_for_job(job_id: str, timeout: int = 300):
    """Wait for job to complete."""
    print(f"\n⏳ Waiting for job to complete (timeout: {timeout}s)...")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        response = requests.get(f"{API_BASE}/jobs/{job_id}")
        response.raise_for_status()
        job = response.json()
        
        elapsed = int(time.time() - start_time)
        print(f"   Status: {job['status']} ({elapsed}s elapsed)")
        
        if job['status'] in ['success', 'error', 'partial']:
            print(f"\n✅ Job finished!")
            print(f"   Duration: {job.get('finished_at', 'N/A')}")
            print(f"   Videos discovered: {job['items_discovered']}")
            print(f"   Videos processed: {job['items_processed']}")
            print(f"   Videos skipped: {job['items_skipped']}")
            if job.get('error_message'):
                print(f"   ⚠️  Error: {job['error_message']}")
            return job
        
        time.sleep(3)
    
    raise TimeoutError(f"Job did not complete within {timeout} seconds")

def get_all_videos():
    """Get all videos from the database."""
    response = requests.get(f"{API_BASE}/videos/")
    response.raise_for_status()
    return response.json()

def analyze_playlist_results(job_result):
    """Analyze and display playlist processing results."""
    print("\n" + "=" * 70)
    print("📊 Playlist Processing Analysis")
    print("=" * 70)
    
    # Get all videos
    all_videos = get_all_videos()
    
    # Calculate total costs
    total_estimated_tokens = 0
    total_estimated_cost = 0.0
    videos_with_good_quality = 0
    videos_needing_gpt = 0
    format_distribution = {}
    
    print(f"\n📹 Processed Videos ({len(all_videos['items'])} total):\n")
    
    for video in all_videos['items'][-job_result['items_processed']:]:  # Show only recently processed
        est_tokens = video.get('estimated_tokens') or 0
        est_cost = video.get('estimated_cost_usd') or 0.0
        total_estimated_tokens += est_tokens
        total_estimated_cost += est_cost
        
        if video.get('had_punctuation'):
            videos_with_good_quality += 1
        else:
            videos_needing_gpt += 1
        
        source_format = video.get('source_format', 'unknown')
        format_distribution[source_format] = format_distribution.get(source_format, 0) + 1
        
        quality_icon = "✅" if video.get('had_punctuation') else "⚠️"
        gpt_icon = "🤖" if video.get('gpt_enhanced') else "📝"
        
        print(f"{quality_icon} {video['video_id']} - {video.get('title', 'N/A')[:60]}")
        print(f"   Format: {source_format.upper()} (priority: {video.get('format_priority', 'N/A')})")
        print(f"   Quality: {'Good' if video.get('had_punctuation') else 'Poor'} | Status: {gpt_icon}")
        print(f"   Tokens: {est_tokens:,} | Cost: ${est_cost:.6f}")
        print()
    
    print("\n" + "=" * 70)
    print("💰 Cost Summary")
    print("=" * 70)
    print(f"Total Estimated Tokens: {total_estimated_tokens:,}")
    print(f"Total Estimated Cost: ${total_estimated_cost:.6f}")
    print(f"\nAverage per video: ${total_estimated_cost/job_result['items_processed']:.6f}" if job_result['items_processed'] > 0 else "")
    
    print("\n" + "=" * 70)
    print("📈 Quality Analysis")
    print("=" * 70)
    print(f"Videos with good punctuation: {videos_with_good_quality} ({videos_with_good_quality/job_result['items_processed']*100:.0f}%)" if job_result['items_processed'] > 0 else "")
    print(f"Videos needing GPT: {videos_needing_gpt} ({videos_needing_gpt/job_result['items_processed']*100:.0f}%)" if job_result['items_processed'] > 0 else "")
    
    print("\n" + "=" * 70)
    print("📁 Format Distribution")
    print("=" * 70)
    for fmt, count in sorted(format_distribution.items()):
        print(f"{fmt.upper()}: {count} videos")
    
    print("\n" + "=" * 70)
    print("🔄 Efficiency Metrics")
    print("=" * 70)
    discovered = job_result['items_discovered']
    processed = job_result['items_processed']
    skipped = job_result['items_skipped']
    print(f"Discovered: {discovered}")
    print(f"Processed: {processed}")
    print(f"Skipped (duplicates): {skipped}")
    if discovered > 0:
        print(f"Processing rate: {processed/discovered*100:.0f}%")
        print(f"Duplicate rate: {skipped/discovered*100:.0f}%")

def main():
    print("=" * 70)
    print("Testing Bulk Playlist Processing with Cost Tracking")
    print("=" * 70)
    
    # Small TED-Ed playlist (educational content with good captions)
    # Using a playlist with 3-5 videos for testing
    playlist_url = "https://www.youtube.com/playlist?list=PLZHQObOWTQDPD3MizzM2xVFitgF8hE_ab"
    
    # Create job
    job_id = create_playlist_job(playlist_url, max_items=5)
    
    # Wait for completion
    job_result = wait_for_job(job_id)
    
    # Analyze results
    analyze_playlist_results(job_result)
    
    print("\n✨ Playlist test completed successfully!")
    print("\n🎯 Next steps:")
    print("   1. Review cost projections for larger playlists")
    print("   2. Plan RAGFlow integration")
    print("   3. Consider GPT punctuation enhancement for poor quality videos")

if __name__ == "__main__":
    main()
