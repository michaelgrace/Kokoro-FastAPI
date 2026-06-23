"""
Comprehensive test for content generation endpoint.

Tests the full workflow:
1. List available LLM models
2. Generate rewritten content using selected model
3. Show token usage and costs
4. Display generated content
"""
import requests
import json

API_BASE = "http://localhost:58000"

def print_separator(title=""):
    print("\n" + "=" * 80)
    if title:
        print(f"  {title}")
        print("=" * 80)

def test_list_models():
    """Test: Get list of available content generation models."""
    print_separator("STEP 1: List Available Models")
    
    response = requests.get(f"{API_BASE}/llm/content-generation", timeout=10)
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n✅ Found {len(data['models'])} content generation models:\n")
        
        for model in data['models']:
            status = "✓ ENABLED" if model['is_enabled'] else "✗ DISABLED"
            default = " [DEFAULT]" if model['is_default'] else ""
            print(f"  {model['id']}{default}")
            print(f"    Provider: {model['provider']}")
            print(f"    Display Name: {model['display_name']}")
            print(f"    Costs: ${model['input_cost_per_1m']:.2f} in / ${model['output_cost_per_1m']:.2f} out (per 1M tokens)")
            print(f"    Status: {status}\n")
        
        return data['models']
    else:
        print(f"❌ Failed to list models: {response.status_code}")
        print(response.text)
        return []

def test_content_generation(llm_model_id=None):
    """Test: Generate rewritten content."""
    print_separator(f"STEP 2: Generate Content (Model: {llm_model_id or 'DEFAULT'})")
    
    # Sample text to rewrite
    original_text = """
    Artificial intelligence is changing the world. Machine learning algorithms 
    can now do things that were impossible before. Deep learning neural networks 
    are being used in many applications. AI is the future of technology.
    """
    
    payload = {
        "original_text": original_text.strip(),
        "settings": {
            "title": "AI Technology Overview",
            "audience_level": "Intermediate",
            "tone": "Professional",
            "style": "Informative",
            "word_count_target": 300
        },
        "refine_prompt": True  # Use prompt refinement
    }
    
    if llm_model_id:
        payload["llm_model_id"] = llm_model_id
    
    print("\n📝 Original Text:")
    print(f'"{original_text.strip()}"')
    print(f"\n⚙️  Settings:")
    print(f"  Audience: {payload['settings']['audience_level']}")
    print(f"  Tone: {payload['settings']['tone']}")
    print(f"  Style: {payload['settings']['style']}")
    print(f"  Prompt Refinement: {'Yes' if payload['refine_prompt'] else 'No'}")
    print("\n🔄 Generating content... (this may take 30-60 seconds)")
    
    try:
        response = requests.post(
            f"{API_BASE}/api/content/generate",
            json=payload,
            timeout=120
        )
        
        if response.status_code == 200:
            result = response.json()
            content_item = result['content_item']
            
            print("\n✅ SUCCESS!")
            print_separator("Generated Content")
            print(f"\n{content_item['content']}\n")
            
            print_separator("Metadata")
            print(f"\nContent ID: {content_item['id']}")
            print(f"Type: {content_item['type']}")
            print(f"Title: {content_item['title']}")
            print(f"Word Count: {content_item['word_count']} words")
            print(f"LLM Used: {content_item['llm_used']}")
            
            print(f"\n💰 Cost Breakdown:")
            if result.get('prompt_refinement_cost'):
                print(f"  Prompt Refinement: ${result['prompt_refinement_cost']:.6f}")
            print(f"  Content Generation: ${content_item['generation_cost']:.6f}")
            print(f"  TOTAL: ${content_item['total_cost']:.6f}")
            
            print(f"\n📊 Token Usage:")
            print(f"  Input: {content_item['input_tokens']:,} tokens")
            print(f"  Output: {content_item['output_tokens']:,} tokens")
            print(f"  Total: {content_item['input_tokens'] + content_item['output_tokens']:,} tokens")
            
            if result.get('refined_prompt'):
                print_separator("Refined Prompt (used for generation)")
                print(f"\n{result['refined_prompt']}\n")
            
            return result
        else:
            print(f"\n❌ ERROR: {response.status_code}")
            print(response.text)
            return None
            
    except requests.exceptions.Timeout:
        print("\n❌ Request timed out (>120s)")
        return None
    except Exception as e:
        print(f"\n❌ Request failed: {e}")
        return None

def main():
    """Run comprehensive content generation test."""
    print_separator("Content Generation API Test Suite")
    print("Testing: POST /api/content/generate with prompt refinement")
    
    # Step 1: List available models
    models = test_list_models()
    
    if not models:
        print("\n❌ Cannot proceed without model list")
        return
    
    # Step 2: Test with default model first
    print("\n\n")
    input("Press Enter to test content generation with DEFAULT model...")
    result = test_content_generation()
    
    if not result:
        print("\n❌ Test failed with default model")
        return
    
    # Step 3: Offer to test with specific models
    print("\n\n")
    test_another = input("Would you like to test with a different model? (y/n): ").lower()
    
    if test_another == 'y':
        print("\nAvailable models:")
        enabled_models = [m for m in models if m['is_enabled']]
        for i, model in enumerate(enabled_models, 1):
            print(f"  {i}. {model['id']} - {model['display_name']}")
        
        try:
            choice = int(input("\nEnter model number: ")) - 1
            selected_model = enabled_models[choice]
            
            print("\n\n")
            input(f"Press Enter to test with {selected_model['display_name']}...")
            test_content_generation(selected_model['id'])
        except (ValueError, IndexError):
            print("Invalid selection")
    
    print_separator("Test Complete")
    print("\n✅ Content generation API is working!")
    print("\nNext steps:")
    print("  1. Test content ideas endpoint: POST /api/content/{id}/ideas")
    print("  2. Test add to KB endpoint: POST /api/content/{id}/add-to-kb")
    print("  3. Start Week 2: UI development (Generated Scripts page)")

if __name__ == "__main__":
    main()
