"""
TOP-TIER MODEL COMPARISON TEST
Tests the 5 best models with cost and quality analysis
"""
import requests
import json
import time
from datetime import datetime

# Test content
test_content = """
Artificial Intelligence (AI) represents one of the most transformative technologies of our time. From machine learning algorithms that power recommendation systems to deep learning models capable of image recognition and natural language processing, AI is revolutionizing how we work, communicate, and solve complex problems.
"""

# Top 5 models to test
models = [
    {
        "id": "gpt-5.1",
        "name": "GPT-5.1 (OpenAI)",
        "tier": "🏆 FLAGSHIP",
        "expected_cost": "~$0.02-0.03"
    },
    {
        "id": "gemini-3-pro-preview",
        "name": "Gemini 3 Pro Preview (Google)",
        "tier": "🏆 FLAGSHIP",
        "expected_cost": "FREE (Preview)"
    },
    {
        "id": "claude-sonnet-4.5",
        "name": "Claude Sonnet 4 (Anthropic)",
        "tier": "🏆 FLAGSHIP",
        "expected_cost": "~$0.015"
    },
    {
        "id": "gemini-2.5-pro",
        "name": "Gemini 2.5 Pro (Google)",
        "tier": "⚡ HIGH-PERFORMANCE",
        "expected_cost": "~$0.005"
    },
    {
        "id": "gpt-4o-mini",
        "name": "GPT-4o Mini (OpenAI)",
        "tier": "💰 BUDGET",
        "expected_cost": "~$0.001"
    }
]

results = []

print("=" * 100)
print(f" TOP-TIER MODEL COMPARISON TEST - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ")
print("=" * 100)
print()
print(f"Test Content: {len(test_content)} characters")
print(f"Settings: Intermediate audience, Professional tone, No prompt refinement")
print()
print("=" * 100)
print()

for model in models:
    print(f"Testing {model['name']} [{model['tier']}]...")
    print(f"  Expected Cost: {model['expected_cost']}")
    
    payload = {
        "original_text": test_content,
        "settings": {
            "title": f"AI Article - {model['name']}",
            "audience_level": "Intermediate",
            "tone": "Professional",
            "style_template": "informative"
        },
        "llm_model_id": model["id"],
        "refine_prompt": False  # Disable for fair comparison
    }
    
    start_time = time.time()
    
    try:
        response = requests.post('http://localhost:58000/api/content/generate', json=payload)
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            content_item = data["content_item"]
            
            # Calculate cost per word
            cost_per_word = content_item["cost_usd"] / content_item["word_count"] if content_item["word_count"] > 0 else 0
            
            results.append({
                "model": model["name"],
                "tier": model["tier"],
                "word_count": content_item["word_count"],
                "cost": content_item["cost_usd"],
                "cost_per_word": cost_per_word,
                "time": elapsed,
                "words_per_second": content_item["word_count"] / elapsed,
                "preview": content_item["content"][:250],
                "content_id": content_item["id"],
                "status": "✅ SUCCESS"
            })
            
            print(f"  ✅ SUCCESS")
            print(f"     Words: {content_item['word_count']}")
            print(f"     Cost: ${content_item['cost_usd']:.6f} (${cost_per_word:.8f} per word)")
            print(f"     Time: {elapsed:.1f}s ({content_item['word_count'] / elapsed:.1f} words/sec)")
            
        else:
            print(f"  ❌ FAILED: HTTP {response.status_code}")
            print(f"     Error: {response.text[:200]}")
            results.append({
                "model": model["name"],
                "tier": model["tier"],
                "word_count": 0,
                "cost": 0,
                "cost_per_word": 0,
                "time": elapsed,
                "words_per_second": 0,
                "preview": "FAILED",
                "content_id": None,
                "status": f"❌ HTTP {response.status_code}"
            })
    
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"  ❌ ERROR: {str(e)[:100]}")
        results.append({
            "model": model["name"],
            "tier": model["tier"],
            "word_count": 0,
            "cost": 0,
            "cost_per_word": 0,
            "time": elapsed,
            "words_per_second": 0,
            "preview": "ERROR",
            "content_id": None,
            "status": f"❌ {str(e)[:50]}"
        })
    
    print()

# ============================================================================
# COMPARISON SUMMARY
# ============================================================================

print("=" * 100)
print(" COMPARISON SUMMARY ")
print("=" * 100)
print()

# Overall comparison table
print(f"{'Model':<40} | {'Tier':<20} | {'Words':<8} | {'Cost':<12} | {'Time':<10} | {'$/Word':<12}")
print("-" * 100)

for r in results:
    tier_display = r["tier"][:18]  # Truncate if needed
    print(f'{r["model"]:<40} | {tier_display:<20} | {r["word_count"]:<8} | ${r["cost"]:<11.6f} | {r["time"]:<9.1f}s | ${r["cost_per_word"]:<11.8f}')

print()
print("=" * 100)
print()

# Best in class
successful_results = [r for r in results if r["word_count"] > 0]

if successful_results:
    print("🏆 BEST IN CLASS:")
    print()
    
    best_quality = max(successful_results, key=lambda x: x["word_count"])
    print(f"  📝 Most Words: {best_quality['model']} ({best_quality['word_count']} words)")
    
    best_cost = min(successful_results, key=lambda x: x["cost_per_word"])
    print(f"  💰 Best Value: {best_cost['model']} (${best_cost['cost_per_word']:.8f} per word)")
    
    best_speed = max(successful_results, key=lambda x: x["words_per_second"])
    print(f"  ⚡ Fastest: {best_speed['model']} ({best_speed['words_per_second']:.1f} words/sec)")
    
    cheapest = min(successful_results, key=lambda x: x["cost"])
    print(f"  💵 Cheapest: {cheapest['model']} (${cheapest['cost']:.6f} total)")
    
    print()

# Quality preview
print("=" * 100)
print(" CONTENT QUALITY PREVIEW (First 250 chars) ")
print("=" * 100)
print()

for r in results:
    print(f"--- {r['model']} [{r['tier']}] ---")
    if r["word_count"] > 0:
        print(r["preview"])
        print(f"... ({r['word_count']} words total)")
    else:
        print(f"Status: {r['status']}")
    print()

print("=" * 100)
print()

# Cost breakdown
print("💰 COST ANALYSIS:")
print()
if successful_results:
    total_cost = sum(r["cost"] for r in successful_results)
    avg_cost = total_cost / len(successful_results)
    print(f"  Total Cost (all tests): ${total_cost:.6f}")
    print(f"  Average Cost per Model: ${avg_cost:.6f}")
    print()
    
    print("  Cost Comparison:")
    for r in sorted(successful_results, key=lambda x: x["cost"]):
        savings_vs_avg = ((avg_cost - r["cost"]) / avg_cost * 100) if avg_cost > 0 else 0
        print(f"    {r['model']:<40} ${r['cost']:>10.6f} ({savings_vs_avg:+.1f}% vs avg)")

print()
print("=" * 100)
print(" TEST COMPLETE ")
print("=" * 100)
print()
print("💡 RECOMMENDATIONS:")
print()
print("  • For BEST QUALITY: Use GPT-5.1 or Gemini 3 Pro Preview")
print("  • For BEST VALUE: Use Gemini 3 Pro Preview (free) or Gemini 2.5 Pro")
print("  • For HIGH VOLUME: Use GPT-4o Mini or Gemini 2.5 Flash")
print("  • For PRODUCTION: Use Claude Sonnet 4 (most reliable & safe)")
print()
print("📄 Full model reference: packages/composer-sandbox/docs/LLM-MODEL-REFERENCE.md")
