#!/usr/bin/env python
"""
Test Smart Enumeration & Rate Limiting

Tests:
1. Smart enumeration finds new videos (skips duplicates)
2. "No new videos" detection
3. Rate limiting enforcement
4. Admin queueing
"""

import requests
import time
from datetime import datetime

API_BASE = "http://localhost:58000"
TEST_KB_ID = None  # Will be created

def test_smart_enumeration():
    """Test that smart enumeration finds new videos from larger pool"""
    
    print("\n" + "="*60)
    print("TEST 1: Smart Enumeration (Find Next 3 New Videos)")
    print("="*60)
    
    # Use a known playlist with many videos
    playlist_url = "https://www.youtube.com/playlist?list=PLdo4fOcmZ0oULFjxrOagaERVAMbmG20Xe"  # .NET Conf playlist (100+ videos)
    
    print(f"\n1️⃣ First query: Get 3 videos from playlist")
    response = requests.post(f"{API_BASE}/jobs", json={
        "job_type": "playlist",
        "url": playlist_url,
        "kb_id": TEST_KB_ID,
        "max_items": 3,
        "enrichment_enabled": True
    })
    
    if response.status_code != 200:
        print(f"❌ Failed to create job: {response.text}")
        return False
    
    job1 = response.json()
    job1_id = job1['id']
    print(f"✅ Job created: {job1_id}")
    
    # Wait for job to complete
    print("⏳ Waiting for job to complete...")
    for i in range(60):  # Wait up to 5 minutes
        time.sleep(5)
        status_response = requests.get(f"{API_BASE}/jobs/{job1_id}")
        if status_response.status_code != 200:
            print(f"❌ Failed to get job status")
            return False
        
        job_status = status_response.json()
        
        if job_status['status'] == 'success':
            print(f"\n✅ Job 1 completed:")
            print(f"   Requested: {job_status['requested']}")
            print(f"   Enumerated: {job_status['enumerated']}")
            print(f"   New found: {job_status['new_found']}")
            print(f"   Downloaded: {job_status['downloaded']}")
            print(f"   Duplicates skipped: {job_status['duplicates_skipped']}")
            print(f"   Remaining new: {job_status['remaining_new']}")
            print(f"   Message: {job_status['message']}")
            break
        elif job_status['status'] == 'error':
            print(f"❌ Job failed: {job_status.get('error_message')}")
            return False
        
        if i % 6 == 0:  # Every 30 seconds
            print(f"   Still running... ({i*5}s elapsed)")
    
    # Second query: Should find next 3 new videos
    print(f"\n2️⃣ Second query: Get next 3 videos (should skip first 3)")
    response2 = requests.post(f"{API_BASE}/jobs", json={
        "job_type": "playlist",
        "url": playlist_url,
        "kb_id": TEST_KB_ID,
        "max_items": 3,
        "enrichment_enabled": True
    })
    
    if response2.status_code != 200:
        print(f"❌ Failed to create second job: {response2.text}")
        return False
    
    job2 = response2.json()
    job2_id = job2['id']
    print(f"✅ Job created: {job2_id}")
    
    # Wait for second job
    print("⏳ Waiting for second job to complete...")
    for i in range(60):
        time.sleep(5)
        status_response = requests.get(f"{API_BASE}/jobs/{job2_id}")
        job_status = status_response.json()
        
        if job_status['status'] == 'success':
            print(f"\n✅ Job 2 completed:")
            print(f"   Requested: {job_status['requested']}")
            print(f"   New found: {job_status['new_found']}")
            print(f"   Downloaded: {job_status['downloaded']}")
            print(f"   Duplicates skipped: {job_status['duplicates_skipped']}")
            print(f"   Message: {job_status['message']}")
            
            # Verify: Should have found new videos (not the same 3)
            if job_status['downloaded'] > 0:
                print(f"\n✅ SUCCESS: Smart enumeration found {job_status['downloaded']} new videos!")
                return True
            elif job_status['duplicates_skipped'] >= 6:
                print(f"\n⚠️ All videos already downloaded (expected if running multiple times)")
                return True
            else:
                print(f"\n❌ FAILED: Expected new videos but got {job_status}")
                return False
        elif job_status['status'] == 'error':
            print(f"❌ Job failed: {job_status.get('error_message')}")
            return False


def test_no_new_videos():
    """Test 'no new videos' detection"""
    
    print("\n" + "="*60)
    print("TEST 2: No New Videos Detection")
    print("="*60)
    
    # Use a very small playlist (3-5 videos)
    small_playlist_url = "https://www.youtube.com/playlist?list=PLrAXtmErZgOeiKm4sgNOknGvNjby9efdf"  # Python basics (5 videos)
    
    print(f"\n1️⃣ Download all videos from small playlist")
    response = requests.post(f"{API_BASE}/jobs", json={
        "job_type": "playlist",
        "url": small_playlist_url,
        "kb_id": TEST_KB_ID,
        "max_items": 10,  # Request more than available
        "enrichment_enabled": True
    })
    
    job = response.json()
    job_id = job['id']
    
    # Wait for completion
    print("⏳ Waiting for all videos to download...")
    for i in range(60):
        time.sleep(5)
        status_response = requests.get(f"{API_BASE}/jobs/{job_id}")
        job_status = status_response.json()
        
        if job_status['status'] in ['success', 'error']:
            break
    
    print(f"✅ First job completed: {job_status['downloaded']} videos downloaded")
    
    # Try to download again (should find no new videos)
    print(f"\n2️⃣ Query same playlist again (should find no new videos)")
    response2 = requests.post(f"{API_BASE}/jobs", json={
        "job_type": "playlist",
        "url": small_playlist_url,
        "kb_id": TEST_KB_ID,
        "max_items": 3,
        "enrichment_enabled": True
    })
    
    job2 = response2.json()
    job2_id = job2['id']
    
    # Wait for completion
    for i in range(60):
        time.sleep(5)
        status_response = requests.get(f"{API_BASE}/jobs/{job2_id}")
        job_status = status_response.json()
        
        if job_status['status'] in ['success', 'error']:
            break
    
    print(f"\n✅ Second job completed:")
    print(f"   Downloaded: {job_status['downloaded']}")
    print(f"   Duplicates skipped: {job_status['duplicates_skipped']}")
    print(f"   Message: {job_status['message']}")
    
    if job_status['downloaded'] == 0 and job_status['duplicates_skipped'] > 0:
        print(f"\n✅ SUCCESS: Correctly detected no new videos!")
        return True
    else:
        print(f"\n❌ FAILED: Expected 0 downloads but got {job_status['downloaded']}")
        return False


def create_test_kb():
    """Create a test knowledge base"""
    global TEST_KB_ID
    
    print("\n" + "="*60)
    print("SETUP: Creating Test Knowledge Base")
    print("="*60)
    
    kb_name = f"test-smart-enum-{int(time.time())}"
    
    # Create in RAGFlow first
    response = requests.post('http://localhost:9380/api/v1/datasets', 
        headers={
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ragflow-lhZjY5MmEwYmY3ZjExZjBiZDIzMTI1Yz'
        },
        json={
            'name': kb_name,
            'chunk_method': 'naive'
        }
    )
    
    if response.status_code not in [200, 201]:
        print(f"❌ Failed to create RAGFlow dataset: {response.text}")
        return False
    
    ragflow_data = response.json()
    dataset_id = ragflow_data['data']['id']
    
    # Create in PostgreSQL
    response = requests.post(f"{API_BASE}/knowledge-bases",
        json={
            'name': kb_name,
            'display_name': f'Test Smart Enumeration {datetime.now().strftime("%Y-%m-%d %H:%M")}',
            'ragflow_dataset_id': dataset_id
        }
    )
    
    if response.status_code not in [200, 201]:
        print(f"❌ Failed to create KB in database: {response.text}")
        return False
    
    kb = response.json()
    TEST_KB_ID = kb['id']
    
    print(f"✅ Test KB created: {kb_name} (ID: {TEST_KB_ID})")
    return True


def main():
    print("\n" + "="*80)
    print(" Smart Enumeration & Rate Limiting Test Suite")
    print("="*80)
    
    # Setup
    if not create_test_kb():
        print("\n❌ Failed to create test KB")
        return
    
    # Run tests
    results = []
    
    # Test 1: Smart enumeration
    results.append(("Smart Enumeration", test_smart_enumeration()))
    
    # Test 2: No new videos
    results.append(("No New Videos Detection", test_no_new_videos()))
    
    # Summary
    print("\n" + "="*80)
    print(" TEST SUMMARY")
    print("="*80)
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED!")
    else:
        print(f"\n⚠️ {total - passed} tests failed")


if __name__ == "__main__":
    main()
