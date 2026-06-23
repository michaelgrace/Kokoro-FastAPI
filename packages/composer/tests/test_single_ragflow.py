#!/usr/bin/env python3
"""
Quick test to verify RAGFlow integration with a single video
"""

import requests
import time
from datetime import datetime

API_BASE = "http://localhost:8000"

# Test with a single short video
VIDEO_URL = "https://www.youtube.com/watch?v=fNk_zzaMoSs"  # 1st video from QuantumLabsChannel

def main():
    print(f"\n{'='*80}")
    print(f"RAGFlow Integration Test - Single Video")
    print(f"{'='*80}\n")
    print(f"Video: {VIDEO_URL}")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Create job
    print("📋 Creating download job...")
    response = requests.post(
        f"{API_BASE}/jobs/",
        json={"url": VIDEO_URL, "job_type": "video"}
    )
    response.raise_for_status()
    job_data = response.json()
    job_id = job_data["id"]
    print(f"   Job ID: {job_id}\n")
    
    # Wait for completion
    print("⏳ Waiting for job to complete...")
    start_time = time.time()
    max_wait = 60  # 1 minute timeout
    
    while True:
        response = requests.get(f"{API_BASE}/jobs/{job_id}")
        response.raise_for_status()
        job = response.json()
        
        status = job["status"]
        print(f"   Status: {status}")
        
        if status in ["success", "failed"]:
            elapsed = time.time() - start_time
            print(f"   Completed in {elapsed:.1f} seconds\n")
            break
        
        if time.time() - start_time > max_wait:
            print(f"   ⚠️  Timeout after {max_wait} seconds\n")
            break
        
        time.sleep(2)
    
    # Get video details
    print("📊 Fetching video details...")
    video_id = VIDEO_URL.split('v=')[1]
    response = requests.get(f"{API_BASE}/videos/{video_id}")
    response.raise_for_status()
    video = response.json()
    
    if video:
        print(f"\n{'='*80}")
        print(f"VIDEO DETAILS")
        print(f"{'='*80}")
        print(f"Title: {video.get('title', 'N/A')}")
        print(f"Video ID: {video.get('video_id', 'N/A')}")
        print(f"Channel ID: {video.get('channel_id', 'N/A')}")
        print(f"Channel Name: {video.get('channel_name', 'N/A')}")
        print(f"Source Format: {video.get('source_format', 'N/A')}")
        print(f"Had Punctuation: {video.get('had_punctuation', 'N/A')}")
        print(f"Quality Score: {video.get('quality_score', 'N/A')}/4")
        print(f"Format Priority: {video.get('format_priority', 'N/A')}")
        print(f"Estimated Cost: ${video.get('estimated_cost_usd', 0):.6f}")
        print(f"Processing Time: {video.get('processing_time_ms', 0)}ms")
        print(f"{'='*80}\n")
        
        # Check transcript
        if video.get('transcript_text_clean'):
            preview = video['transcript_text_clean'][:200]
            print(f"📝 Transcript Preview ({len(video['transcript_text_clean'])} chars):")
            print(f"   {preview}...\n")
        
        # Expected RAGFlow status
        print(f"{'='*80}")
        print(f"EXPECTED RAGFLOW STATUS")
        print(f"{'='*80}")
        if video.get('had_punctuation'):
            channel_name = video.get('channel_name') or video.get('channel_id', 'unknown')
            print(f"✅ Should be uploaded to RAGFlow")
            print(f"   Collection: YouTube-{channel_name}")
            print(f"   Document ID: {video.get('video_id', 'N/A')}")
            print(f"   Quality: High (no GPT enhancement needed)")
            print(f"   Cost: $0.00 (direct upload)")
        else:
            print(f"⚠️  Should be logged as needing enhancement")
            print(f"   (Phase 2 - GPT punctuation not yet implemented)")
        print(f"{'='*80}\n")
    else:
        print("⚠️  No videos found in database\n")
    
    print(f"\n{'='*80}")
    print(f"NEXT STEPS")
    print(f"{'='*80}")
    print("1. Check API logs for RAGFlow upload confirmation:")
    print("   docker compose logs api --tail=50 | Select-String 'RAGFlow|Uploaded'")
    print()
    print("2. Check RAGFlow UI:")
    print("   http://localhost:9380")
    print("   Look for collection: YouTube-QuantumLabsChannel")
    print(f"{'='*80}\n")

if __name__ == "__main__":
    main()
