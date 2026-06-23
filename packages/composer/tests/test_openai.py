"""Test content generation with GPT-4o-mini (OpenAI - we have the key!)."""
import requests
import json

# Test with OpenAI since we have that key working
payload = {
    "original_text": """
    Artificial intelligence is changing the world. Machine learning algorithms 
    can now do things that were impossible before. Deep learning neural networks 
    are being used in many applications. AI is the future of technology.
    """.strip(),
    "settings": {
        "title": "AI Technology Overview",
        "audience_level": "Intermediate",
        "tone": "Professional",
        "style": "Informative"
    },
    "llm_model_id": "gpt-4o-mini",  # Use OpenAI
    "refine_prompt": False  # Skip refinement to avoid Gemini quota issue
}

print("=" * 80)
print("Testing Content Generation with GPT-4o-mini (OpenAI)")
print("=" * 80)
print(f"\n📝 Original Text ({len(payload['original_text'].split())} words):")
print(f'"{payload["original_text"]}"')
print(f"\n⚙️  Settings:")
for key, value in payload['settings'].items():
    print(f"  {key}: {value}")
print(f"\n🤖 LLM: {payload['llm_model_id']}")
print(f"🔧 Prompt Refinement: {'Yes' if payload['refine_prompt'] else 'No (skipping to avoid Gemini quota)'}")
print("\n🔄 Generating content... (30-60 seconds)\n")

try:
    response = requests.post(
        "http://localhost:58000/api/content/generate",
        json=payload,
        timeout=120
    )
    
    print(f"Status: {response.status_code}\n")
    
    if response.status_code == 200:
        result = response.json()
        content_item = result['content_item']
        
        print("=" * 80)
        print("✅ SUCCESS! Generated Content:")
        print("=" * 80)
        print(f"\n{content_item['content']}\n")
        
        print("=" * 80)
        print("📊 Metadata")
        print("=" * 80)
        print(f"Content ID: {content_item['id']}")
        print(f"Type: {content_item['type']}")
        print(f"Title: {content_item['title']}")
        print(f"Word Count: {content_item['word_count']} words")
        print(f"LLM Used: {content_item['llm_used']}")
        
        print(f"\n💰 Cost Breakdown:")
        print(f"  Generation: ${content_item['generation_cost']:.6f}")
        print(f"  TOTAL: ${content_item['total_cost']:.6f}")
        
        print(f"\n📊 Token Usage:")
        print(f"  Input: {content_item['input_tokens']:,} tokens")
        print(f"  Output: {content_item['output_tokens']:,} tokens")
        print(f"  Total: {content_item['input_tokens'] + content_item['output_tokens']:,} tokens")
        
        print("\n" + "=" * 80)
        print("✅ Week 1 Day 3-5 Backend: WORKING!")
        print("=" * 80)
        print("\nNext steps:")
        print("  1. Fix Google AI Studio access (create new API key)")
        print("  2. Get Anthropic key when Cloudflare is back")
        print("  3. Start Week 2: UI development")
        
    else:
        print(f"❌ ERROR: {response.status_code}")
        print(response.text)
        
except requests.exceptions.Timeout:
    print("❌ Request timed out (>120s)")
except Exception as e:
    print(f"❌ Request failed: {e}")
