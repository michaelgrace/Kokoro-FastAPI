"""Quick test of GPT-5.1"""
import requests

payload = {
    "original_text": "AI is transforming technology.",
    "settings": {
        "title": "GPT-5.1 Test",
        "audience_level": "Intermediate",
        "tone": "Professional"
    },
    "llm_model_id": "gpt-5.1",
    "refine_prompt": False
}

print("Testing GPT-5.1...")
response = requests.post('http://localhost:58000/api/content/generate', json=payload)

if response.status_code == 200:
    data = response.json()
    content_item = data["content_item"]
    print(f"✅ SUCCESS!")
    print(f"  Words: {content_item['word_count']}")
    print(f"  Cost: ${content_item['cost_usd']:.6f}")
    print(f"  Model: {content_item['llm_used']}")
    print(f"\n  Preview:\n{content_item['content'][:300]}...")
else:
    print(f"❌ FAILED: {response.status_code}")
    print(response.text)
