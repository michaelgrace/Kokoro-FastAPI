#!/usr/bin/env python3
"""
Test RAGFlow integration with a single video.
"""
import requests
import time
import os

API_BASE = "http://localhost:58000"

print("=" * 70)
print("Testing RAGFlow Integration (Phase 1)")
print("=" * 70)

# Check current RAGFlow settings
print("\n📋 Current Configuration:")
print(f"   API Base: {API_BASE}")
print(f"   RAGFlow Enabled: Check .env file (RAGFLOW_ENABLED)")
print(f"   RAGFlow URL: Check .env file (RAGFLOW_API_URL)")

# Test with a fresh video
video_url = "https://www.youtube.com/watch?v=aircAruvnKk"  # 3Blue1Brown - Neural Networks
print(f"\n📥 Creating job for: {video_url}")
print("   Expected: High quality captions → Direct RAGFlow upload")

response = requests.post(
    f"{API_BASE}/jobs/",
    json={
        "job_type": "video",
        "url": video_url,
        "enrichment_enabled": False
    }
)

if response.status_code != 200:
    print(f"❌ Failed to create job: {response.status_code}")
    print(response.text)
    exit(1)

job = response.json()
job_id = job['id']
print(f"✅ Job created: {job_id}")

# Wait for processing
print("\n⏳ Waiting for processing...")
for i in range(30):
    time.sleep(2)
    job_response = requests.get(f"{API_BASE}/jobs/{job_id}")
    job_data = job_response.json()
    
    if job_data['status'] in ['success', 'error']:
        break
    print(f"   Status: {job_data['status']} ({i*2}s elapsed)")

print(f"\n✅ Job finished: {job_data['status']}")
print(f"   Processed: {job_data['items_processed']}")
print(f"   Skipped: {job_data['items_skipped']}")

# Get video details
video_id = video_url.split('v=')[1]
video_response = requests.get(f"{API_BASE}/videos/{video_id}")

if video_response.status_code == 200:
    video = video_response.json()
    print(f"\n📊 Video Details:")
    print(f"   Title: {video['title']}")
    print(f"   Channel: {video.get('channel_name', 'N/A')}")
    print(f"   Format: {video.get('source_format', 'N/A')}")
    print(f"   Quality: {'✅ Good' if video.get('had_punctuation') else '⚠️ Poor'}")
    print(f"   Estimated Cost: ${video.get('estimated_cost_usd', 0):.6f}")

print("\n" + "=" * 70)
print("🔍 Check API Logs for RAGFlow Upload Status")
print("=" * 70)
print("\nTo enable RAGFlow integration:")
print("1. Set RAGFLOW_ENABLED=true in .env")
print("2. Set RAGFLOW_API_URL=http://ragflow:9380 (or your RAGFlow URL)")
print("3. Set RAGFLOW_API_KEY=your-api-key")
print("4. Restart API: docker compose restart api")
print("\nLook for log messages:")
print("   ✅ = Successfully uploaded to RAGFlow")
print("   ⚠️  = Quality check - needs enhancement (Phase 2)")
print("   ❌ = Upload failed")
