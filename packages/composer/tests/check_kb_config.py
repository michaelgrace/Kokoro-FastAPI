#!/usr/bin/env python3
"""Check RAGFlow KB chunk configuration."""

import sys
sys.path.insert(0, '/app')

import requests
from api.config import settings

kb_id = '03be3574c0d711f08b62125c83314095'  # BTI Training
url = f'{settings.ragflow_api_url}/api/v1/datasets/{kb_id}'
headers = {'Authorization': f'Bearer {settings.ragflow_api_key}'}

response = requests.get(url, headers=headers, timeout=10)
result = response.json()
kb = result.get('data', {})

print('=' * 60)
print('BTI TRAINING KB CONFIGURATION')
print('=' * 60)
print(f'Name: {kb.get("name")}')
print(f'Chunk Method: {kb.get("chunk_method")}')
print(f'Chunks: {kb.get("chunk_num", 0)}')
print(f'Documents: {kb.get("document_count", 0)}')
print()

# Get parser config
parser_config = kb.get('parser_config', {})
if parser_config:
    print('Parser Config:')
    for key, value in parser_config.items():
        print(f'  {key}: {value}')
else:
    print('Parser Config: Default (not customized)')
