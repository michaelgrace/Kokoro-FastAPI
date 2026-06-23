"""Compare all 3 LLM providers side-by-side"""
import requests
import json
import time

test_content = """
Artificial Intelligence (AI) represents one of the most transformative technologies of our time. From machine learning algorithms that power recommendation systems to deep learning models capable of image recognition and natural language processing, AI is revolutionizing how we work, communicate, and solve complex problems.
"""

models = [
    {"id": "gemini-2.5-pro", "name": "Gemini 2.5 Pro (Google)"},
    {"id": "gpt-4o-mini", "name": "GPT-4o-mini (OpenAI)"},
    {"id": "claude-sonnet-4.5", "name": "Claude Sonnet 4.5 (Anthropic)"}
]

results = []

print('=' * 80)
print(' LLM PROVIDER COMPARISON TEST ')
print('=' * 80)
print()

for model in models:
    print(f'Testing {model["name"]}...')
    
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
    response = requests.post('http://localhost:58000/api/content/generate', json=payload)
    elapsed = time.time() - start_time
    
    if response.status_code == 200:
        data = response.json()
        content_item = data["content_item"]
        
        results.append({
            "model": model["name"],
            "word_count": content_item["word_count"],
            "cost": content_item["cost_usd"],
            "time": elapsed,
            "preview": content_item["content"][:200]
        })
        print(f'  ✅ {content_item["word_count"]} words | ${content_item["cost_usd"]:.6f} | {elapsed:.1f}s')
    else:
        print(f'  ❌ Failed: {response.status_code}')
        results.append({
            "model": model["name"],
            "word_count": 0,
            "cost": 0,
            "time": elapsed,
            "preview": "FAILED"
        })
    print()

# Summary table
print('=' * 80)
print(' COMPARISON SUMMARY ')
print('=' * 80)
print()
print(f'{"Model":<35} | {"Words":<8} | {"Cost":<10} | {"Time":<8} | {"$/Word"}')
print('-' * 80)

for r in results:
    cost_per_word = r["cost"] / r["word_count"] if r["word_count"] > 0 else 0
    print(f'{r["model"]:<35} | {r["word_count"]:<8} | ${r["cost"]:<9.6f} | {r["time"]:<7.1f}s | ${cost_per_word:.7f}')

print()
print('=' * 80)
print()

# Show quality comparison
print('CONTENT QUALITY PREVIEW (First 200 chars of each):')
print()
for r in results:
    print(f'--- {r["model"]} ---')
    print(r["preview"])
    print()
