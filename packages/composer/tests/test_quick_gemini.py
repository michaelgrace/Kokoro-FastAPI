"""Quick test with Gemini 1.5 Pro (we have the key for this)."""
import requests
import json

# Test with Gemini 1.5 Pro since we have Google API key
payload = {
    "original_text": "AI is transforming everything. Machine learning is powerful.",
    "settings": {
        "title": "AI Overview",
        "audience_level": "Beginner",
        "tone": "Casual",
        "style": "Simple"
    },
    "llm_model_id": "gemini-1.5-pro",  # Override to use Gemini
    "refine_prompt": False  # Skip refinement to test direct generation
}

print("Testing with Gemini 1.5 Pro...")
print(json.dumps(payload, indent=2))

response = requests.post(
    "http://localhost:58000/api/content/generate",
    json=payload,
    timeout=120
)

print(f"\nStatus: {response.status_code}")
if response.status_code == 200:
    result = response.json()
    print("\n✅ SUCCESS!")
    print("=" * 80)
    print(result['content_item']['content'])
    print("=" * 80)
    print(f"\nCost: ${result['content_item']['total_cost']:.6f}")
    print(f"Tokens: {result['content_item']['input_tokens'] + result['content_item']['output_tokens']}")
else:
    print(f"Error: {response.text}")
