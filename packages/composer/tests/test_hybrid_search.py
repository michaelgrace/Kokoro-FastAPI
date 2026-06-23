#!/usr/bin/env python3
"""Compare semantic-only vs hybrid search for Week 9 retrieval."""

import sys
sys.path.insert(0, '/app')

from api.utils.ragflow import get_ragflow_client

client = get_ragflow_client()
kb_id = '03be3574c0d711f08b62125c83314095'  # BTI Training

print("=" * 70)
print("HYBRID SEARCH TEST: Week 9 Retrieval")
print("=" * 70)
print()

# Test 1: Semantic-only (old behavior - high vector weight)
print("TEST 1: SEMANTIC-ONLY (vector_weight=0.9, no keywords)")
print("-" * 70)
result1 = client.retrieve_chunks(
    dataset_ids=[kb_id],
    question="Week 9 Creating a Support System",
    top_k=5,
    vector_similarity_weight=0.9,  # 90% semantic
    enable_keywords=False
)

if result1:
    chunks = result1.get('chunks', [])
    print(f"✅ Retrieved {len(chunks)} chunks\n")
    for i, chunk in enumerate(chunks, 1):
        doc = chunk.get('document_keyword', 'Unknown')
        sim = chunk.get('similarity', 0)
        vec_sim = chunk.get('vector_similarity', 0)
        term_sim = chunk.get('term_similarity', 0)
        content = chunk.get('content', '')[:150].replace('\n', ' ')
        
        print(f"{i}. Similarity: {sim:.3f} (vector: {vec_sim:.3f}, term: {term_sim:.3f})")
        print(f"   {content}...")
        print()

print("\n" + "=" * 70)

# Test 2: Hybrid search (new behavior - balanced)
print("TEST 2: HYBRID SEARCH (vector_weight=0.3, keywords=True)")
print("-" * 70)
result2 = client.retrieve_chunks(
    dataset_ids=[kb_id],
    question="Week 9 Creating a Support System",
    top_k=5,
    vector_similarity_weight=0.3,  # 30% semantic, 70% keyword
    enable_keywords=True
)

if result2:
    chunks = result2.get('chunks', [])
    print(f"✅ Retrieved {len(chunks)} chunks\n")
    for i, chunk in enumerate(chunks, 1):
        doc = chunk.get('document_keyword', 'Unknown')
        sim = chunk.get('similarity', 0)
        vec_sim = chunk.get('vector_similarity', 0)
        term_sim = chunk.get('term_similarity', 0)
        content = chunk.get('content', '')[:150].replace('\n', ' ')
        
        # Highlight if "Week 9" appears in content
        has_week9 = "Week 9" in content or "Week 9" in chunk.get('content', '')
        marker = "🎯" if has_week9 else "  "
        
        print(f"{marker} {i}. Similarity: {sim:.3f} (vector: {vec_sim:.3f}, term: {term_sim:.3f})")
        print(f"   {content}...")
        if has_week9:
            print(f"   ✅ Contains 'Week 9'")
        print()

print("=" * 70)
print("ANALYSIS")
print("=" * 70)
print("🎯 = Chunk contains 'Week 9' (correct week)")
print()
print("Semantic-only: Matches meaning but ignores 'Week 9' keyword")
print("Hybrid search: Combines meaning + keyword matching for better precision")
print()
print("Expected: Hybrid should rank 'Week 9' chunks higher")
