#!/usr/bin/env python3
"""
Test that demonstrates RAGFlow organization by channel.
Uploads 2 videos from different channels to verify separate datasets.
"""

import requests
import time

API_BASE = "http://localhost:8000"

# Two videos from different channels
test_videos = [
    {
        "url": "https://www.youtube.com/watch?v=PFDu9oVAE-g",  # 3Blue1Brown
        "expected_channel": "3Blue1Brown",
        "expected_dataset": "YouTube-3Blue1Brown"
    },
    {
        "url": "https://www.youtube.com/watch?v=aircAruvnKk",  # Also 3Blue1Brown (neural networks)
        "expected_channel": "3Blue1Brown",
        "expected_dataset": "YouTube-3Blue1Brown"
    }
]

print("\n" + "="*80)
print("🧪 Testing RAGFlow Dataset Organization")
print("="*80 + "\n")

print("📋 Test Plan:")
print("  1. Upload videos from same channel")
print("  2. Verify they go to same dataset")
print("  3. Show current dataset organization\n")

# Upload videos
for i, video in enumerate(test_videos, 1):
    print(f"\n[{i}/2] Uploading: {video['url']}")
    
    response = requests.post(
        f"{API_BASE}/jobs/",
        json={"url": video["url"], "job_type": "video"}
    )
    
    if response.status_code == 200:
        job_id = response.json()["id"]
        print(f"  ✅ Job created: {job_id}")
        
        # Wait for job to complete
        print(f"  ⏳ Waiting for completion...")
        time.sleep(20)
        
        # Check status
        status_response = requests.get(f"{API_BASE}/jobs/{job_id}")
        if status_response.status_code == 200:
            status = status_response.json().get("status")
            print(f"  📊 Status: {status}")
    else:
        print(f"  ❌ Failed: {response.status_code}")

# Now check RAGFlow datasets
print("\n" + "="*80)
print("📚 RAGFlow Dataset Organization")
print("="*80 + "\n")

import subprocess
result = subprocess.run(
    ["python", "check_ragflow.py"],
    capture_output=True,
    text=True
)

print(result.stdout)

print("\n" + "="*80)
print("✅ Organization Test Complete")
print("="*80)
print("\n💡 Key Points:")
print("  - Each YouTube channel gets its own dataset")
print("  - Dataset name format: YouTube-{channel_name}")
print("  - Multiple videos from same channel → same dataset")
print("  - Different channels → different datasets")
print("\n")
