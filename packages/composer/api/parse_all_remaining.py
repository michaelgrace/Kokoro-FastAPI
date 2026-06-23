#!/usr/bin/env python
"""Parse all remaining UNSTART documents"""
import requests
import time

RAGFLOW_API_URL = "http://host.docker.internal:9380"
RAGFLOW_API_KEY = "ragflow-lhZjY5MmEwYmY3ZjExZjBiZDIzMTI1Yz"
DATASET_ID = "89e65f48c00811f0978e125c83314095"

headers = {
    "Authorization": f"Bearer {RAGFLOW_API_KEY}",
    "Content-Type": "application/json"
}

# Get all documents
response = requests.get(f"{RAGFLOW_API_URL}/api/v1/datasets/{DATASET_ID}/documents", headers=headers)
docs = response.json().get("data", {}).get("docs", [])
unstarted = [d for d in docs if d.get("run") == "UNSTART"]

print(f"📊 Found {len(unstarted)} documents to parse\n")

if not unstarted:
    print("✅ All documents already processed!")
    exit(0)

# Collect document IDs
doc_ids = [d["id"] for d in unstarted]
doc_names = [d["name"] for d in unstarted]

print("Documents to parse:")
for name in doc_names:
    print(f"  - {name}")

print(f"\n🔄 Triggering batch parse...")

# Trigger parsing for all documents at once
parse_response = requests.post(
    f"{RAGFLOW_API_URL}/api/v1/datasets/{DATASET_ID}/chunks",
    headers=headers,
    json={"document_ids": doc_ids}
)

if parse_response.status_code == 200:
    result = parse_response.json()
    if result.get('code') == 0:
        print(f"✅ Batch parsing triggered successfully!")
    else:
        print(f"❌ Error: {result}")
else:
    print(f"❌ Failed: {parse_response.status_code} - {parse_response.text}")
    exit(1)

print(f"\n⏳ Waiting 30 seconds for processing...")
time.sleep(30)

# Check results
response = requests.get(f"{RAGFLOW_API_URL}/api/v1/datasets/{DATASET_ID}/documents", headers=headers)
docs = response.json().get("data", {}).get("docs", [])

print(f"\n📈 Results:")
print(f"{'Document':<30} {'Status':<12} {'Chunks':<8} {'Tokens':<10}")
print("=" * 70)

done_count = 0
running_count = 0
for doc in docs[:15]:  # Show first 15
    name = doc["name"][:28]
    status = doc["run"]
    chunks = doc.get("chunk_count", 0)
    tokens = doc.get("token_count", 0)
    
    if status == "DONE":
        done_count += 1
    elif status in ["RUNNING", "PENDING"]:
        running_count += 1
    
    print(f"{name:<30} {status:<12} {chunks:<8} {tokens:<10}")

print(f"\n✅ Completed: {done_count} documents")
print(f"⏳ Processing: {running_count} documents")
print(f"📊 Total chunks created: {sum(d.get('chunk_count', 0) for d in docs)}")
