#!/usr/bin/env python3
"""
Test RAGFlow integration with 3 Quantum-themed channels.
Downloads newest 3 videos from each channel and uploads to RAGFlow.
"""
import requests
import time
import json
from datetime import datetime

API_BASE = "http://localhost:8000"

# Test channels
CHANNELS = [
    {
        "url": "https://www.youtube.com/@QuantumLabsChannel",
        "name": "QuantumLabsChannel",
        "max_items": 3
    },
    {
        "url": "https://www.youtube.com/@QuantumShiftChannel",
        "name": "QuantumShiftChannel",
        "max_items": 3
    },
    {
        "url": "https://www.youtube.com/@QuantumWiseyt",
        "name": "QuantumWiseyt",
        "max_items": 3
    }
]

def create_channel_job(channel_url: str, max_items: int = 3):
    """Create a job to process a YouTube channel."""
    print(f"\n📥 Creating job for: {channel_url}")
    print(f"   Max items: {max_items}")
    
    response = requests.post(
        f"{API_BASE}/jobs/",
        json={
            "job_type": "channel",
            "url": channel_url,
            "max_items": max_items,
            "enrichment_enabled": False
        }
    )
    
    if response.status_code != 200:
        print(f"❌ Failed to create job: {response.status_code}")
        print(response.text)
        return None
    
    job = response.json()
    print(f"✅ Job created: {job['id']}")
    print(f"   Status: {job['status']}")
    return job['id']

def wait_for_job(job_id: str, timeout: int = 300):
    """Wait for job to complete with progress updates."""
    print(f"\n⏳ Waiting for job to complete (timeout: {timeout}s)...")
    start_time = time.time()
    
    last_status = None
    
    while time.time() - start_time < timeout:
        response = requests.get(f"{API_BASE}/jobs/{job_id}")
        if response.status_code != 200:
            print(f"❌ Failed to get job status: {response.status_code}")
            return None
        
        job = response.json()
        elapsed = int(time.time() - start_time)
        
        # Only print if status changed or every 5 seconds
        if job['status'] != last_status or elapsed % 5 == 0:
            print(f"   Status: {job['status']} - Discovered: {job['items_discovered']}, "
                  f"Processed: {job['items_processed']}, Skipped: {job['items_skipped']} "
                  f"({elapsed}s elapsed)")
            last_status = job['status']
        
        if job['status'] in ['success', 'error', 'partial']:
            print(f"\n✅ Job finished: {job['status']}")
            print(f"   Duration: {elapsed}s")
            print(f"   Discovered: {job['items_discovered']}")
            print(f"   Processed: {job['items_processed']}")
            print(f"   Skipped: {job['items_skipped']}")
            if job.get('error_message'):
                print(f"   ⚠️  Error: {job['error_message']}")
            return job
        
        time.sleep(3)
    
    print(f"❌ Timeout after {timeout}s")
    return None

def get_channel_stats(channel_name: str):
    """Get statistics for videos from a specific channel."""
    # Note: This would require a new endpoint to filter by channel
    # For now, we'll just fetch recent videos and filter
    response = requests.get(f"{API_BASE}/videos/")
    if response.status_code != 200:
        return None
    
    all_videos = response.json()
    # Filter by channel name (approximate - would need proper channel_id filter)
    channel_videos = [v for v in all_videos.get('items', []) if channel_name.lower() in str(v).lower()]
    
    return {
        "total_videos": len(channel_videos),
        "channel_name": channel_name
    }

def main():
    print("=" * 80)
    print("Testing RAGFlow Integration with 3 Quantum Channels")
    print("=" * 80)
    print(f"\nTest Configuration:")
    print(f"   Channels: {len(CHANNELS)}")
    print(f"   Videos per channel: 3 (newest)")
    print(f"   Total expected: {len(CHANNELS) * 3} videos")
    print(f"   RAGFlow: ENABLED (check .env)")
    
    results = []
    total_start_time = time.time()
    
    for idx, channel in enumerate(CHANNELS, 1):
        print("\n" + "=" * 80)
        print(f"Processing Channel {idx}/{len(CHANNELS)}: {channel['name']}")
        print("=" * 80)
        
        # Create job
        job_id = create_channel_job(channel['url'], channel['max_items'])
        if not job_id:
            results.append({
                "channel": channel['name'],
                "status": "failed_to_create_job"
            })
            continue
        
        # Wait for completion
        job_result = wait_for_job(job_id, timeout=180)
        if not job_result:
            results.append({
                "channel": channel['name'],
                "status": "timeout"
            })
            continue
        
        results.append({
            "channel": channel['name'],
            "status": job_result['status'],
            "discovered": job_result['items_discovered'],
            "processed": job_result['items_processed'],
            "skipped": job_result['items_skipped'],
            "job_id": job_id
        })
    
    total_elapsed = int(time.time() - total_start_time)
    
    # Summary
    print("\n" + "=" * 80)
    print("📊 FINAL SUMMARY")
    print("=" * 80)
    
    total_processed = sum(r.get('processed', 0) for r in results)
    total_skipped = sum(r.get('skipped', 0) for r in results)
    total_discovered = sum(r.get('discovered', 0) for r in results)
    
    print(f"\n⏱️  Total Time: {total_elapsed}s ({total_elapsed/60:.1f} minutes)")
    print(f"📹 Total Videos Discovered: {total_discovered}")
    print(f"✅ Total Videos Processed: {total_processed}")
    print(f"⏭️  Total Videos Skipped: {total_skipped}")
    
    print(f"\n📊 Per-Channel Results:")
    for result in results:
        status_icon = "✅" if result['status'] == 'success' else "❌"
        print(f"\n{status_icon} {result['channel']}")
        print(f"   Status: {result['status']}")
        if 'discovered' in result:
            print(f"   Discovered: {result['discovered']}")
            print(f"   Processed: {result['processed']}")
            print(f"   Skipped: {result['skipped']}")
    
    print("\n" + "=" * 80)
    print("💰 Cost Analysis")
    print("=" * 80)
    avg_cost_per_video = 0.0045  # From our tests
    estimated_cost = total_processed * avg_cost_per_video
    print(f"Estimated processing cost: ${estimated_cost:.4f}")
    print(f"Actual cost: $0.00 (high-quality direct upload)")
    
    print("\n" + "=" * 80)
    print("📚 RAGFlow Collections Created")
    print("=" * 80)
    print("Expected collections in RAGFlow:")
    for channel in CHANNELS:
        print(f"   • YouTube-{channel['name']}")
    
    print("\n" + "=" * 80)
    print("🔍 Next Steps")
    print("=" * 80)
    print("1. Check API logs: docker compose logs api --tail=100")
    print("2. Look for: ✅ Uploaded {video_id} to RAGFlow")
    print("3. Verify in RAGFlow UI:")
    print("   - 3 collections created (one per channel)")
    print(f"   - {total_processed} documents total")
    print("   - Rich metadata on each document")
    print("4. Test search in RAGFlow!")
    
    if total_processed == 0:
        print("\n⚠️  WARNING: No videos were processed!")
        print("   Possible reasons:")
        print("   - All videos already exist (check skipped count)")
        print("   - Channels have no videos")
        print("   - API error (check logs)")

if __name__ == "__main__":
    main()
