#!/usr/bin/env python
"""Test automatic parsing trigger"""
import sys
import time
from api.utils.ragflow import upload_video_to_ragflow, get_ragflow_client
import requests

DATASET_ID = "89e65f48c00811f0978e125c83314095"
TEST_VIDEO_ID = "test_autoparsing_123"
TEST_TITLE = "Test Auto Parsing"
TEST_CONTENT = """This is a test transcript to verify automatic parsing.
It contains multiple lines and sentences.
Each line should be properly chunked by RAGFlow's naive chunking method.
The parsing should be triggered automatically after upload.
This test verifies the end-to-end upload and parse flow."""

print("📤 Uploading test document with auto-parse trigger...")
success = upload_video_to_ragflow(
    dataset_id=DATASET_ID,
    video_id=TEST_VIDEO_ID,
    title=TEST_TITLE,
    content=TEST_CONTENT
)

if not success:
    print("❌ Upload failed!")
    sys.exit(1)

print("✅ Upload successful!")
print("⏳ Waiting 10 seconds for parsing to complete...")
time.sleep(10)

# Check document status
client = get_ragflow_client()
headers = client._get_headers()
response = requests.get(
    f"{client.api_url}/datasets/{DATASET_ID}/documents",
    headers=headers
)

if response.status_code == 200:
    docs = response.json().get('data', {}).get('docs', [])
    for doc in docs:
        if TEST_VIDEO_ID in doc['name']:
            print(f"\n📊 Document Status:")
            print(f"  Name: {doc['name']}")
            print(f"  Run: {doc['run']}")
            print(f"  Chunks: {doc.get('chunk_count', 0)}")
            print(f"  Progress: {doc.get('progress', 0)}")
            print(f"  Progress Message: {doc.get('progress_msg', 'N/A')}")
            
            if doc['run'] == 'DONE' and doc.get('chunk_count', 0) > 0:
                print(f"\n🎉 SUCCESS! Auto-parsing worked - {doc.get('chunk_count')} chunks created!")
                sys.exit(0)
            elif doc['run'] in ['RUNNING', 'PENDING']:
                print(f"\n⏳ Parsing in progress... check again in a few seconds")
                sys.exit(0)
            else:
                print(f"\n⚠️ Parsing not started or failed")
                sys.exit(1)
            break
    else:
        print(f"❌ Could not find uploaded document!")
        sys.exit(1)
else:
    print(f"❌ Failed to check status: {response.status_code}")
    sys.exit(1)
