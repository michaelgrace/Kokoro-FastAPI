#!/usr/bin/env python3
"""List all RAGFlow knowledge bases accessible with current API key."""

import sys
sys.path.insert(0, '/app')

import requests
from api.config import settings

def list_kbs():
    url = f'{settings.ragflow_api_url}/api/v1/datasets?page=1&page_size=50'
    headers = {'Authorization': f'Bearer {settings.ragflow_api_key}'}
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('code') == 0:
                datasets = result.get('data', [])
                print(f'✅ Found {len(datasets)} knowledge bases:\n')
                for ds in datasets:
                    name = ds.get('name', 'Unknown')
                    kb_id = ds.get('id', 'N/A')
                    chunks = ds.get('chunk_num', 0)
                    docs = ds.get('document_count', 0)
                    print(f'📚 {name}')
                    print(f'   ID: {kb_id}')
                    print(f'   Chunks: {chunks}, Documents: {docs}')
                    print()
            else:
                print(f'❌ Error code {result.get("code")}: {result.get("message")}')
        else:
            print(f'❌ HTTP {response.status_code}: {response.text[:200]}')
    except Exception as e:
        print(f'❌ Error: {e}')

if __name__ == '__main__':
    list_kbs()
