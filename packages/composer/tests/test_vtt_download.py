#!/usr/bin/env python3
"""
Test script to download a YouTube video with JSON3 subtitles and extract plain text.
Tests the streamlined JSON3 → text extraction (no VTT conversion needed).
"""
import requests
import time
import json

API_BASE = "http://localhost:58000"

def create_download_job(video_url: str):
    """Create a job to download a video with subtitles."""
    print(f"\n📥 Creating download job for: {video_url}")
    
    response = requests.post(
        f"{API_BASE}/jobs/",
        json={
            "job_type": "video",
            "url": video_url,
            "max_items": None,
            "enrichment_enabled": False  # We just want the raw VTT
        }
    )
    response.raise_for_status()
    job = response.json()
    print(f"✅ Job created: {job['id']}")
    print(f"   Status: {job['status']}")
    return job['id']

def check_job_status(job_id: str):
    """Check the status of a job."""
    response = requests.get(f"{API_BASE}/jobs/{job_id}")
    response.raise_for_status()
    return response.json()

def wait_for_job(job_id: str, timeout: int = 120):
    """Wait for a job to complete."""
    print(f"\n⏳ Waiting for job to complete (timeout: {timeout}s)...")
    
    start_time = time.time()
    while time.time() - start_time < timeout:
        job = check_job_status(job_id)
        status = job['status']
        
        if status == 'success':
            print(f"✅ Job completed successfully!")
            print(f"   Duration: {job.get('finished_at', 'N/A')}")
            return job
        elif status == 'error':
            print(f"❌ Job failed!")
            print(f"   Error: {job.get('error', 'Unknown error')}")
            return job
        elif status == 'canceled':
            print(f"⚠️  Job was canceled")
            return job
        
        # Still processing
        print(f"   Status: {status} ({int(time.time() - start_time)}s elapsed)")
        time.sleep(5)
    
    print(f"⏱️  Timeout reached!")
    return None

def get_video_info(video_id: str):
    """Get information about a downloaded video."""
    response = requests.get(f"{API_BASE}/videos/{video_id}")
    response.raise_for_status()
    return response.json()

def download_transcript_file(video_id: str, output_path: str):
    """Download the transcript text file for a video."""
    print(f"\n📄 Downloading transcript for video: {video_id}")
    
    response = requests.get(f"{API_BASE}/videos/{video_id}/transcript")
    response.raise_for_status()
    
    with open(output_path, 'wb') as f:
        f.write(response.content)
    
    print(f"✅ Transcript saved to: {output_path}")
    
    # Show first few lines
    with open(output_path, 'r', encoding='utf-8') as f:
        content = f.read()
        preview = content[:500] if len(content) > 500 else content
        print(f"\n📋 Transcript preview ({len(content)} chars total):")
        print("=" * 60)
        print(preview)
        if len(content) > 500:
            print("...")
        print("=" * 60)

def main():
    """Main test function."""
    # Use a short educational video with good English captions
    # This is a 2-minute TED-Ed video about the science of static electricity
    video_url = "https://www.youtube.com/watch?v=yc2-363MIQs"
    
    # OPTIONAL: Test with auto-generated captions (uncomment to test)
    # video_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Rick Astley - auto captions
    
    print("=" * 70)
    print("Testing JSON3 Text Extraction Pipeline")
    print("=" * 70)
    
    try:
        # Create download job
        job_id = create_download_job(video_url)
        
        # Wait for completion
        job = wait_for_job(job_id, timeout=120)
        
        if not job or job['status'] != 'success':
            print("\n❌ Job did not complete successfully")
            return
        
        # Extract video ID from URL
        video_id = video_url.split('v=')[1].split('&')[0]
        
        # Get video info
        video = get_video_info(video_id)
        
        print(f"\n📊 Video Information:")
        # Basic info
        basic = {
            "video_id": video.get("video_id"),
            "title": video.get("title"),
            "channel_id": video.get("channel_id"),
        }
        print(json.dumps(basic, indent=2))
        
        # Processing metadata
        if video.get("source_format"):
            quality_status = "✅ Good" if video.get("had_punctuation") else "⚠️  Poor"
            gpt_status = "🤖 GPT Enhanced" if video.get("gpt_enhanced") else "📝 Original"
            processing_time = video.get("processing_time_ms", 0)
            est_cost = video.get("estimated_cost_usd") or 0
            est_tokens = video.get("estimated_tokens") or 0
            
            print(f"\n📊 Processing Metadata:")
            print(f"   Format: {video['source_format'].upper()} (priority: {video.get('format_priority', 'N/A')})")
            print(f"   Quality: {quality_status}")
            print(f"   Status: {gpt_status}")
            print(f"   Processing Time: {processing_time}ms")
            print(f"   Subtitle Kind: {video.get('selected_sub_kind', 'N/A')}")
            
            if est_cost and est_cost > 0:
                print(f"\n💰 Cost Estimate:")
                print(f"   Estimated Tokens: {est_tokens:,}")
                print(f"   Estimated Cost: ${est_cost:.6f}")
                if video.get("actual_tokens_used"):
                    print(f"   Actual Tokens: {video['actual_tokens_used']:,}")
                    actual_cost = (video['actual_tokens_used'] / est_tokens) * est_cost if est_tokens > 0 else 0
                    print(f"   Actual Cost: ${actual_cost:.6f}")
        
        if video.get("duplicate_group"):
            print(f"\n🔄 Duplicate Group: {video['duplicate_group']}")
        
        # Download transcript
        output_path = f"d:\\GitHub\\monorepo\\packages\\downloader\\test_{video_id}.txt"
        download_transcript_file(video_id, output_path)
        
        print("\n✨ Test completed successfully!")
        print(f"\n🎯 Next steps:")
        print(f"   1. Review the transcript: {output_path}")
        print(f"   2. Send to OpenAI gpt-3.5-turbo for punctuation")
        print(f"   3. Store in RAGFlow knowledge base")
        print(f"\n📊 Pipeline efficiency:")
        print(f"   ✅ No VTT conversion (saved processing time)")
        print(f"   ✅ Direct JSON3 text extraction")
        print(f"   ✅ Ready for punctuation API")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
