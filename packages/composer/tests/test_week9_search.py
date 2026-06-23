#!/usr/bin/env python3
"""Test RAGFlow semantic search with different Week 9 queries."""

import sys
sys.path.insert(0, '/app')
from api.utils.ragflow import get_ragflow_client

client = get_ragflow_client()
kb_id = '03be3574c0d711f08b62125c83314095'

# Test 1: Generic 'Week 9' query
print('=' * 60)
print('TEST 1: Generic "Week 9 of Dreambuilder" query')
print('=' * 60)
result1 = client.retrieve_chunks(
    dataset_ids=[kb_id],
    question='Week 9 of Dreambuilder course',
    top_k=3
)
if result1:
    for i, chunk in enumerate(result1.get('chunks', []), 1):
        content_preview = chunk.get('content', '')[:200].replace('\n', ' ')
        sim = chunk.get('similarity', 0)
        print(f'\n{i}. Similarity: {sim:.3f}')
        print(f'   Preview: {content_preview}...')

# Test 2: Specific topic query
print('\n\n' + '=' * 60)
print('TEST 2: "Creating a Support System" query')
print('=' * 60)
result2 = client.retrieve_chunks(
    dataset_ids=[kb_id],
    question='Creating a Support System, Establishing Your Partners in Believing',
    top_k=3
)
if result2:
    for i, chunk in enumerate(result2.get('chunks', []), 1):
        content_preview = chunk.get('content', '')[:200].replace('\n', ' ')
        sim = chunk.get('similarity', 0)
        print(f'\n{i}. Similarity: {sim:.3f}')
        print(f'   Preview: {content_preview}...')

# Test 3: Exact title query
print('\n\n' + '=' * 60)
print('TEST 3: "Week 9 Creating a Support System" query')
print('=' * 60)
result3 = client.retrieve_chunks(
    dataset_ids=[kb_id],
    question='Week 9 Creating a Support System Partners in Believing',
    top_k=3
)
if result3:
    for i, chunk in enumerate(result3.get('chunks', []), 1):
        content_preview = chunk.get('content', '')[:200].replace('\n', ' ')
        sim = chunk.get('similarity', 0)
        print(f'\n{i}. Similarity: {sim:.3f}')
        print(f'   Preview: {content_preview}...')
