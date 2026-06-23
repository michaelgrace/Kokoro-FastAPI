#!/usr/bin/env python
"""Check RAGFlow document chunking status"""
import requests

RAGFLOW_API_URL = "http://host.docker.internal:9380"
RAGFLOW_API_KEY = "ragflow-lhZjY5MmEwYmY3ZjExZjBiZDIzMTI1Yz"
DATASET_ID = "89e65f48c00811f0978e125c83314095"

headers = {"Authorization": f"Bearer {RAGFLOW_API_KEY}"}
response = requests.get(f"{RAGFLOW_API_URL}/api/v1/datasets/{DATASET_ID}/documents", headers=headers)

if response.status_code != 200:
    print(f"❌ Error: {response.status_code}")
    print(response.text)
    exit(1)

result = response.json()
print(f"Response keys: {result.keys()}")
print(f"Full response: {result}\n")

data = result.get("data", {})
if isinstance(data, dict):
    docs = data.get("docs", [])
else:
    docs = data if isinstance(data, list) else []

print(f"📊 Total documents in RAGFlow: {len(docs)}\n")

if not docs:
    print("No documents found!")
    exit(0)

print(f"{'Document Name':<30} {'Status':<12} {'Chunks':<8} {'Tokens':<10}")
print("=" * 70)

for doc in docs[:10]:
    name = doc.get("name", "unknown")[:28]
    status = doc.get("run", "UNKNOWN")
    chunks = doc.get("chunk_count", 0)  # Fixed: chunk_count not chunk_num
    tokens = doc.get("token_count", 0)
    print(f"{name:<30} {status:<12} {chunks:<8} {tokens:<10}")

# Count by status
status_counts = {}
for doc in docs:
    status = doc.get("run", "UNKNOWN")
    status_counts[status] = status_counts.get(status, 0) + 1

print(f"\n📈 Status Summary:")
for status, count in status_counts.items():
    print(f"  {status}: {count} documents")
