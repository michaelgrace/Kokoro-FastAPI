"""Test curator API endpoints."""
import requests
import json

API_BASE = "http://localhost:8001"

def test_enumerate_channel():
    """Test Phase 1: Fast enumeration of channel."""
    print("\n=== TEST 1: Enumerate Channel ===")
    
    response = requests.post(
        f"{API_BASE}/curator/enumerate",
        json={
            "source_url": "https://www.youtube.com/@QuantumLabsChannel",
            "max_videos": 3
        }
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\nCurator List Created:")
        print(f"  ID: {data['id']}")
        print(f"  Channel: {data['channel_name']}")
        print(f"  Total Videos: {data['total_videos']}")
        print(f"  Already Downloaded: {data['already_downloaded']}")
        print(f"  Not Checked: {data['not_checked']}")
        return data['id']
    else:
        print(f"Error: {response.text}")
        return None

def test_get_curator_list(curator_list_id):
    """Test getting full curator list with items."""
    print(f"\n=== TEST 2: Get Curator List {curator_list_id} ===")
    
    response = requests.get(f"{API_BASE}/curator/{curator_list_id}")
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\nSummary:")
        print(f"  Total: {data['summary']['total_videos']}")
        print(f"  Available: {data['summary']['available_for_download']}")
        
        print(f"\nVideos:")
        for item in data['items'][:3]:  # Show first 3
            print(f"  - {item['title'][:50]}...")
            print(f"    Video ID: {item['video_id']}")
            print(f"    Already Downloaded: {item['already_downloaded']}")
            print(f"    Has Transcript: {item['has_transcript']}")
        
        return data['items']
    else:
        print(f"Error: {response.text}")
        return None

def test_check_transcripts(curator_list_id, video_ids):
    """Test Phase 2: Check transcripts for selected videos."""
    print(f"\n=== TEST 3: Check Transcripts ===")
    
    response = requests.post(
        f"{API_BASE}/curator/{curator_list_id}/check-transcripts",
        json={
            "video_ids": video_ids,
            "rate_limit_delay": 1.5
        }
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\nChecked: {data['checked_count']} videos")
        
        for result in data['results']:
            print(f"\n  Video: {result['video_id']}")
            print(f"  Title: {result.get('title', 'N/A')[:50]}...")
            print(f"  Has Transcript: {result.get('has_transcript', 'N/A')}")
            print(f"  Type: {result.get('transcript_type', 'N/A')}")
    else:
        print(f"Error: {response.text}")

def test_quota_status():
    """Test getting quota status."""
    print(f"\n=== TEST 4: Quota Status ===")
    
    response = requests.get(f"{API_BASE}/curator/quota/status")
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\nDaily Quota:")
        print(f"  Downloaded Today: {data['videos_downloaded_today']}")
        print(f"  Limit: {data['quota_limit']}")
        print(f"  Remaining: {data['remaining']}")
    else:
        print(f"Error: {response.text}")

def test_queue_videos(curator_list_id, video_ids):
    """Test Phase 3: Queue videos for drip processing."""
    print(f"\n=== TEST 5: Queue Videos ===")
    
    response = requests.post(
        f"{API_BASE}/curator/{curator_list_id}/queue-selected",
        json={
            "video_ids": video_ids[:2],  # Only queue 2 videos for testing
            "spread_hours": 8
        }
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\nQueued: {data['queued_count']} videos")
        print(f"Spread Over: {data['spread_over_hours']} hours")
        print(f"Quota Used: {data['quota_used']}/{data['quota_limit']}")
        
        print(f"\nScheduled Jobs:")
        for job in data['scheduled_jobs']:
            print(f"  [{job['position']}/{job['total']}] {job['title'][:40]}...")
            print(f"    Scheduled: {job['scheduled_at']}")
    else:
        print(f"Error: {response.text}")

def main():
    """Run all tests."""
    print("=" * 70)
    print("CURATOR API TEST SUITE")
    print("=" * 70)
    
    # Test 1: Enumerate
    curator_list_id = test_enumerate_channel()
    if not curator_list_id:
        print("\n❌ Enumeration failed, cannot continue")
        return
    
    # Test 2: Get full list
    items = test_get_curator_list(curator_list_id)
    if not items:
        print("\n❌ Get curator list failed, cannot continue")
        return
    
    # Test 3: Check transcripts for first 2 videos
    video_ids = [item['video_id'] for item in items[:2]]
    test_check_transcripts(curator_list_id, video_ids)
    
    # Test 4: Check quota
    test_quota_status()
    
    # Test 5: Queue videos
    test_queue_videos(curator_list_id, video_ids)
    
    print("\n" + "=" * 70)
    print("✅ ALL TESTS COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    main()
