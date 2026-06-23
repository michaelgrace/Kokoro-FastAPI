#!/usr/bin/env python
"""Trigger RAGFlow document parsing to create chunks"""
import requests
import time

RAGFLOW_API_URL = "http://host.docker.internal:9380"
RAGFLOW_API_KEY = "ragflow-lhZjY5MmEwYmY3ZjExZjBiZDIzMTI1Yz"
DATASET_ID = "89e65f48c00811f0978e125c83314095"

headers = {"Authorization": f"Bearer {RAGFLOW_API_KEY}"}

# Get all documents
response = requests.get(f"{RAGFLOW_API_URL}/api/v1/datasets/{DATASET_ID}/documents", headers=headers)
if response.status_code != 200:
    print(f"❌ Error fetching documents: {response.status_code}")
    exit(1)

docs = response.json().get("data", {}).get("docs", [])
unstarted = [d for d in docs if d.get("run") == "UNSTART"]

print(f"📊 Found {len(unstarted)} documents in UNSTART status\n")

if not unstarted:
    print("✅ All documents are already processed!")
    exit(0)

# Try to parse documents
for doc in unstarted:
    doc_id = doc["id"]
    doc_name = doc["name"]
    
    print(f"🔄 Parsing {doc_name}...", end=" ", flush=True)
    
    # RAGFlow parse API endpoint
    parse_response = requests.post(
        f"{RAGFLOW_API_URL}/api/v1/datasets/{DATASET_ID}/documents/{doc_id}/run",
        headers=headers
    )
    
    if parse_response.status_code == 200:
        print("✅ Triggered")
    else:
        print(f"❌ Failed ({parse_response.status_code})")
        print(f"   Response: {parse_response.text}")

print(f"\n⏳ Waiting 5 seconds for parsing to start...")
time.sleep(5)

# Check status again
response = requests.get(f"{RAGFLOW_API_URL}/api/v1/datasets/{DATASET_ID}/documents", headers=headers)
docs = response.json().get("data", {}).get("docs", [])

print(f"\n📈 Status after triggering:")
for doc in docs[:7]:
    name = doc["name"][:25]
    status = doc["run"]
    chunks = doc["chunk_count"]
    print(f"  {name:<27} {status:<12} {chunks} chunks")
