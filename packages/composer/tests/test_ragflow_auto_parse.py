#!/usr/bin/env python
"""Upload with run=True to auto-parse"""
import requests

RAGFLOW_API_URL = "http://host.docker.internal:9380"
RAGFLOW_API_KEY = "ragflow-lhZjY5MmEwYmY3ZjExZjBiZDIzMTI1Yz"
DATASET_ID = "89e65f48c00811f0978e125c83314095"

headers = {"Authorization": f"Bearer {RAGFLOW_API_KEY}"}

# Try uploading a new test file with run=1 (auto-parse on upload)
test_content = """This is a test transcript.
It has multiple sentences.
Each sentence should be properly chunked.
The chunking process should happen automatically.
This is testing the RAGFlow parsing pipeline."""

import tempfile
import os

# Create temp file
with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
    f.write(test_content)
    temp_path = f.name

try:
    # Upload with run=1 parameter
    with open(temp_path, 'rb') as f:
        files = {'file': ('test_auto_parse.txt', f, 'text/plain')}
        data = {
            'run': '1'  # Auto-parse on upload
        }
        
        response = requests.post(
            f"{RAGFLOW_API_URL}/api/v1/datasets/{DATASET_ID}/documents",
            headers=headers,
            files=files,
            data=data
        )
    
    print(f"Upload status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.status_code == 200:
        result = response.json()
        if result.get('code') == 0:
            doc_id = result['data'][0]['id']
            print(f"\n✅ Uploaded with doc_id: {doc_id}")
            print(f"Checking status in 5 seconds...")
            
            import time
            time.sleep(5)
            
            # Check document status
            doc_response = requests.get(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{DATASET_ID}/documents",
                headers=headers
            )
            
            docs = doc_response.json().get('data', {}).get('docs', [])
            for doc in docs:
                if doc['id'] == doc_id:
                    print(f"\n📊 Document Status:")
                    print(f"  Name: {doc['name']}")
                    print(f"  Run: {doc['run']}")
                    print(f"  Chunks: {doc['chunk_count']}")
                    print(f"  Progress: {doc['progress']}")
                    break
        
finally:
    os.unlink(temp_path)
