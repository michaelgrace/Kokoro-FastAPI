#!/usr/bin/env python3
"""Check RAGFlow KB chunk configuration with error handling."""

import sys
sys.path.insert(0, '/app')

import requests
import json
from api.config import settings

kb_id = '03be3574c0d711f08b62125c83314095'  # BTI Training
url = f'{settings.ragflow_api_url}/api/v1/datasets/{kb_id}'
headers = {'Authorization': f'Bearer {settings.ragflow_api_key}'}

print('Fetching KB config from:', url)
response = requests.get(url, headers=headers, timeout=10)
print('Status:', response.status_code)
print()

result = response.json()
print('Full response:')
print(json.dumps(result, indent=2))
