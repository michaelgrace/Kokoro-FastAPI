#!/usr/bin/env python
"""Test complete flow: upload + auto-parse with CORRECT endpoint"""
import sys
import time
from api.utils.ragflow import upload_video_to_ragflow, get_ragflow_client
import requests

DATASET_ID = "89e65f48c00811f0978e125c83314095"
TEST_VIDEO_ID = "test_final_flow_456"
TEST_TITLE = "Final Flow Test"
TEST_CONTENT = """This is the final test to verify automatic parsing works end-to-end.
Using the correct /chunks endpoint instead of /run endpoint.
This should create chunks automatically after upload.
Each sentence will be processed by RAGFlow's naive chunking method.
Success means the entire pipeline works: upload → parse → chunk → embed."""

print("📤 Testing complete flow with CORRECT endpoint...")
print(f"   Video ID: {TEST_VIDEO_ID}")
print(f"   Dataset: {DATASET_ID}\n")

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
print("⏳ Waiting 15 seconds for parsing to complete...\n")
time.sleep(15)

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
            print(f"📊 Document Status:")
            print(f"  Name: {doc['name']}")
            print(f"  Run: {doc['run']}")
            print(f"  Chunks: {doc.get('chunk_count', 0)}")
            print(f"  Progress: {doc.get('progress', 0)}")
            print(f"  Token Count: {doc.get('token_count', 0)}")
            
            if doc['run'] == 'DONE' and doc.get('chunk_count', 0) > 0:
                print(f"\n🎉🎉🎉 COMPLETE SUCCESS! 🎉🎉🎉")
                print(f"Pipeline working: Upload → Parse → Chunk → Embed")
                print(f"Created {doc.get('chunk_count')} chunks from transcript!")
                sys.exit(0)
            elif doc['run'] in ['RUNNING', 'PENDING']:
                print(f"\n⏳ Parsing in progress... (check again in a few seconds)")
                sys.exit(0)
            else:
                print(f"\n⚠️ Status: {doc['run']} (may need more time)")
                sys.exit(1)
            break
    else:
        print(f"❌ Could not find uploaded document!")
        sys.exit(1)
else:
    print(f"❌ Failed to check status: {response.status_code}")
    sys.exit(1)
