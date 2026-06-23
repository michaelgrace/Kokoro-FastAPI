"""
Test script for prompt refinement endpoint with Gemini.
"""
import requests
import json

# API endpoint
API_URL = "http://localhost:58000/api/prompts/refine"

# Test payload
payload = {
    "base_prompt": "Write a blog post about artificial intelligence and machine learning.",
    "settings": {
        "audience_level": "Intermediate",
        "tone": "Professional",
        "style": "Informative"
    }
}

print("Testing Prompt Refinement Endpoint with Gemini 2.5 Pro")
print("=" * 70)
print(f"API URL: {API_URL}")
print(f"Base Prompt: {payload['base_prompt']}")
print(f"Settings: {json.dumps(payload['settings'], indent=2)}")
print("\nSending request...")
print("=" * 70)

try:
    response = requests.post(API_URL, json=payload, timeout=120)
    
    print(f"\nStatus Code: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print("\n✅ SUCCESS!")
        print("=" * 70)
        print(f"\nRefined Prompt:\n{result.get('refined_prompt', 'N/A')}")
        print("\n" + "=" * 70)
        print(f"Model Used: {result.get('model_used', 'N/A')}")
        print(f"Input Tokens: {result.get('input_tokens', 'N/A')}")
        print(f"Output Tokens: {result.get('output_tokens', 'N/A')}")
        print(f"Cost (USD): ${result.get('cost_usd', 'N/A')}")
        print(f"Duration: {result.get('duration_seconds', 'N/A')}s")
    else:
        print(f"\n❌ ERROR: {response.status_code}")
        print(response.text)
        
except requests.exceptions.RequestException as e:
    print(f"\n❌ Request failed: {e}")
