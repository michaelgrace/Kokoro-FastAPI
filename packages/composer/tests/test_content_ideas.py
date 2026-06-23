"""Test content ideas endpoint"""
import requests
import json

# Use the GPT-4o-mini content item we created earlier
content_id = '6ed50f57-43e9-4bde-8e14-330fecd02f8c'

# Request payload
payload = {
    'categories': ['youtube_titles', 'curiosity_hooks', 'thumbnail_concepts', 'search_questions', 'viewer_problems', 'related_topics']
}

print('Testing Content Ideas Generation...')
print(f'Content ID: {content_id}')
print(f'Categories: {len(payload["categories"])}')
print()

# Make request
response = requests.post(
    f'http://localhost:58000/api/content/{content_id}/ideas',
    json=payload
)

if response.status_code == 200:
    data = response.json()
    print('✅ SUCCESS!')
    print()
    print(f'Cost: ${data["cost_usd"]:.6f}')
    print()
    
    # Show sample ideas from each category
    ideas = data['ideas']
    for category in payload['categories']:
        if category in ideas and ideas[category]:
            print(f'--- {category.upper().replace("_", " ")} ---')
            for i, idea in enumerate(ideas[category][:2], 1):  # Show first 2
                print(f'  {i}. {idea}')
            if len(ideas[category]) > 2:
                print(f'  ... and {len(ideas[category]) - 2} more')
            print()
else:
    print(f'❌ FAILED: Status {response.status_code}')
    print(response.text)
