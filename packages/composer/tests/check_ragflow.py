#!/usr/bin/env python3
"""Quick script to check RAGFlow datasets and documents."""

import requests
import json
from typing import Dict, Any

RAGFLOW_URL = "http://localhost:8080"
API_KEY = "ragflow-M2ZjkxZDQwYTBkMDExZjBhMTRhZDYwNz"

def get_headers() -> Dict[str, str]:
    """Get API headers."""
    return {"Authorization": f"Bearer {API_KEY}"}

def list_datasets():
    """List all datasets."""
    response = requests.get(
        f"{RAGFLOW_URL}/api/v1/datasets",
        headers=get_headers()
    )
    
    if response.status_code == 200:
        result = response.json()
        datasets = result.get("data", [])
        
        print(f"\n{'='*80}")
        print(f"📚 RAGFlow Datasets ({len(datasets)} total)")
        print(f"{'='*80}\n")
        
        for ds in datasets:
            print(f"📂 {ds['name']}")
            print(f"   ID: {ds['id']}")
            print(f"   Description: {ds.get('description', 'N/A')}")
            print(f"   Documents: {ds.get('document_count', 0)}")
            print(f"   Chunks: {ds.get('chunk_count', 0)}")
            print(f"   Created: {ds.get('create_date', 'N/A')}")
            print(f"   Chunk Method: {ds.get('chunk_method', 'N/A')}")
            print()
        
        return datasets
    else:
        print(f"❌ Error: {response.status_code} - {response.text}")
        return []

def list_documents(dataset_id: str, dataset_name: str):
    """List documents in a dataset."""
    response = requests.get(
        f"{RAGFLOW_URL}/api/v1/datasets/{dataset_id}/documents",
        headers=get_headers(),
        params={"page": 1, "page_size": 100}
    )
    
    if response.status_code == 200:
        result = response.json()
        docs = result.get("data", {}).get("docs", [])
        total = result.get("data", {}).get("total", 0)
        
        print(f"\n{'='*80}")
        print(f"📄 Documents in '{dataset_name}' ({total} total)")
        print(f"{'='*80}\n")
        
        for doc in docs:
            print(f"📝 {doc['name']}")
            print(f"   ID: {doc['id']}")
            print(f"   Size: {doc.get('size', 0):,} bytes")
            print(f"   Status: {doc.get('run', 'unknown')}")
            print(f"   Progress: {doc.get('progress', 0):.1f}%")
            print(f"   Chunks: {doc.get('chunk_count', 0)}")
            print(f"   Tokens: {doc.get('token_count', 0):,}")
            print(f"   Created: {doc.get('create_date', 'N/A')}")
            if doc.get('progress_msg'):
                print(f"   Message: {doc['progress_msg']}")
            print()
    else:
        print(f"❌ Error: {response.status_code} - {response.text}")

def get_document_content(dataset_id: str, document_id: str, preview_chars: int = 500):
    """Get document content preview."""
    # Note: RAGFlow API might not have a direct content endpoint
    # This is a placeholder for when we want to check content
    print(f"\n💡 To view document content, check RAGFlow UI:")
    print(f"   http://localhost:8080/knowledge/{dataset_id}")

def main():
    """Main execution."""
    print("\n🔍 Checking RAGFlow Knowledge Base...\n")
    
    # List all datasets
    datasets = list_datasets()
    
    # List documents for each dataset
    for ds in datasets:
        list_documents(ds['id'], ds['name'])
    
    if not datasets:
        print("\n⚠️  No datasets found. Upload some videos with RAGFlow enabled!\n")
    else:
        print(f"\n{'='*80}")
        print(f"✅ Total: {len(datasets)} dataset(s)")
        total_docs = sum(ds.get('document_count', 0) for ds in datasets)
        total_chunks = sum(ds.get('chunk_count', 0) for ds in datasets)
        print(f"✅ Documents: {total_docs}")
        print(f"✅ Chunks: {total_chunks}")
        print(f"\n🌐 View in UI: http://localhost:8080")
        print(f"{'='*80}\n")

if __name__ == "__main__":
    main()
