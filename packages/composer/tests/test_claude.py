"""Test Claude Sonnet 4.5 content generation"""
import requests
import json

# Test content
test_content = """
Artificial Intelligence (AI) represents one of the most transformative technologies of our time. From machine learning algorithms that power recommendation systems to deep learning models capable of image recognition and natural language processing, AI is revolutionizing how we work, communicate, and solve complex problems.
"""

# Content generation payload
payload = {
    "original_text": test_content,
    "settings": {
        "title": "AI Technology Article - Claude Sonnet 4.5",
        "audience_level": "Intermediate",
        "tone": "Professional",
        "style_template": "informative"
    },
    "llm_model_id": "claude-sonnet-4.5",  # Claude Sonnet 4.5
    "refine_prompt": True
}

print('🧪 Testing Claude Sonnet 4.5 Content Generation...')
print(f'Original text: {len(test_content)} chars')
print(f'Model: {payload["llm_model_id"]}')
print(f'Prompt refinement: {payload["refine_prompt"]}')
print()

# Make request
response = requests.post(
    'http://localhost:58000/api/content/generate',
    json=payload
)

if response.status_code == 200:
    data = response.json()
    content_item = data["content_item"]
    
    print('✅ SUCCESS - Claude Sonnet 4.5 Working!')
    print()
    print(f'📊 Metrics:')
    print(f'  - Model Used: {content_item["llm_used"]}')
    print(f'  - Word Count: {content_item["word_count"]} words')
    print(f'  - Cost: ${content_item["cost_usd"]:.6f}')
    print()
    
    if data.get("refined_prompt"):
        print(f'🔧 Prompt Refinement:')
        print(f'  - Refinement Cost: ${data["prompt_refinement_cost"]:.6f}')
        print(f'  - Total Cost: ${content_item["cost_usd"] + data["prompt_refinement_cost"]:.6f}')
        print()
    
    print(f'📝 Generated Content (first 500 chars):')
    print('-' * 80)
    print(content_item["content"][:500])
    print('-' * 80)
    print()
    print(f'💾 Content ID: {content_item["id"]}')
else:
    print(f'❌ FAILED: Status {response.status_code}')
    print(response.text)
