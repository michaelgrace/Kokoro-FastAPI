"""
Multi-Model Test Suite
Tests both Gemini 1.5 Pro and GPT-4o-mini for content generation
"""
import requests
import json
from datetime import datetime

API_BASE = "http://localhost:58000"

def print_separator(title="", char="="):
    print(f"\n{char * 80}")
    if title:
        print(f"  {title}")
        print(f"{char * 80}")

def test_model(model_id, model_name, skip_refinement=False):
    """Test content generation with specific model."""
    print_separator(f"Testing: {model_name}", "=")
    
    original_text = """
    Artificial intelligence is revolutionizing industries worldwide. Machine learning 
    algorithms can now process vast amounts of data and identify patterns that were 
    previously invisible to human analysts. Deep learning neural networks are powering 
    everything from self-driving cars to medical diagnosis systems.
    """
    
    payload = {
        "original_text": original_text.strip(),
        "settings": {
            "title": f"AI Technology Article - {model_name}",
            "audience_level": "Intermediate",
            "tone": "Professional",
            "style": "Informative"
        },
        "llm_model_id": model_id,
        "refine_prompt": not skip_refinement
    }
    
    print(f"\n📝 Original Text ({len(original_text.strip())} chars):")
    print(f'"{original_text.strip()[:150]}..."')
    print(f"\n⚙️  Configuration:")
    print(f"  Model: {model_name} (ID: {model_id})")
    print(f"  Audience: {payload['settings']['audience_level']}")
    print(f"  Tone: {payload['settings']['tone']}")
    print(f"  Prompt Refinement: {'Yes' if not skip_refinement else 'No (skipped)'}")
    
    print(f"\n🔄 Generating content... (may take 30-60 seconds)")
    print(f"   Timestamp: {datetime.now().strftime('%H:%M:%S')}")
    
    try:
        start_time = datetime.now()
        response = requests.post(
            f"{API_BASE}/api/content/generate",
            json=payload,
            timeout=120
        )
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        if response.status_code == 200:
            result = response.json()
            content_item = result['content_item']
            
            print(f"\n✅ SUCCESS! (took {duration:.1f}s)")
            
            print_separator("Generated Content", "-")
            print(f"\n{content_item['content']}\n")
            
            print_separator("Performance Metrics", "-")
            print(f"\n📊 Tokens:")
            print(f"  Input:  {content_item['input_tokens']:>6,} tokens")
            print(f"  Output: {content_item['output_tokens']:>6,} tokens")
            print(f"  Total:  {content_item['input_tokens'] + content_item['output_tokens']:>6,} tokens")
            
            print(f"\n💰 Costs:")
            if result.get('prompt_refinement_cost'):
                print(f"  Prompt Refinement: ${result['prompt_refinement_cost']:>10.6f}")
            print(f"  Content Generation: ${content_item['generation_cost']:>10.6f}")
            print(f"  {'─' * 40}")
            print(f"  TOTAL COST:        ${content_item['total_cost']:>10.6f}")
            
            print(f"\n📝 Content Stats:")
            print(f"  Word Count: {content_item['word_count']} words")
            print(f"  Duration: {duration:.2f} seconds")
            print(f"  Speed: {content_item['word_count']/duration:.1f} words/sec")
            
            if result.get('refined_prompt') and not skip_refinement:
                print_separator("Refined Prompt (How We Asked the LLM)", "-")
                refined = result['refined_prompt']
                print(f"\n{refined[:500]}{'...' if len(refined) > 500 else ''}\n")
            
            return True
        else:
            print(f"\n❌ ERROR: {response.status_code}")
            print(response.text)
            return False
            
    except requests.exceptions.Timeout:
        print(f"\n❌ Request timed out (>120s)")
        return False
    except Exception as e:
        print(f"\n❌ Request failed: {e}")
        return False

def main():
    """Run multi-model test suite."""
    print_separator("Multi-Model Content Generation Test Suite")
    print("Testing Gemini 1.5 Pro and GPT-4o-mini")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = {}
    
    # Test 1: Gemini 2.5 Pro (with prompt refinement)
    print("\n\n" + "🔵 " * 40)
    input("Press Enter to test Gemini 2.5 Pro...")
    results['gemini'] = test_model(
        model_id="gemini-2.5-pro",
        model_name="Gemini 2.5 Pro (Google)",
        skip_refinement=False
    )
    
    # Test 2: GPT-4o-mini (with prompt refinement)
    print("\n\n" + "🟢 " * 40)
    input("Press Enter to test GPT-4o-mini...")
    results['gpt4o-mini'] = test_model(
        model_id="gpt-4o-mini",
        model_name="GPT-4o-mini (OpenAI)",
        skip_refinement=False
    )
    
    # Summary
    print_separator("Test Results Summary", "=")
    print(f"\n✅ Gemini 2.5 Pro:  {'PASSED' if results['gemini'] else 'FAILED'}")
    print(f"✅ GPT-4o-mini:     {'PASSED' if results['gpt4o-mini'] else 'FAILED'}")
    
    if all(results.values()):
        print("\n🎉 All tests passed! Both models working perfectly.")
        print("\n✅ Week 1 Day 3-5: Core API Endpoints - COMPLETE")
        print("\nNext steps:")
        print("  1. Add Anthropic API key when Cloudflare is back")
        print("  2. Test Claude Sonnet 4.5")
        print("  3. Move to Week 2: UI Development (Generated Scripts page)")
    else:
        print("\n⚠️  Some tests failed. Check error messages above.")
    
    print_separator("Test Complete")

if __name__ == "__main__":
    main()
