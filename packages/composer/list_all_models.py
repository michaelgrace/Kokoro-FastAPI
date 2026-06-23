"""List all available models from Google, OpenAI, and Anthropic"""
import google.generativeai as genai
import openai
import anthropic
import os
import json

print("=" * 80)
print(" COMPREHENSIVE LLM MODEL INVENTORY - November 19, 2025 ")
print("=" * 80)
print()

# ============================================================================
# GOOGLE GEMINI MODELS
# ============================================================================
print("=" * 80)
print(" GOOGLE GEMINI MODELS ")
print("=" * 80)
print()

genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))
models = [m for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]

for m in sorted(models, key=lambda x: x.name, reverse=True):
    print(f"Model: {m.name}")
    print(f"  Display Name: {m.display_name}")
    if m.description:
        desc = m.description[:150] + '...' if len(m.description) > 150 else m.description
        print(f"  Description: {desc}")
    print()

# ============================================================================
# OPENAI GPT MODELS
# ============================================================================
print("=" * 80)
print(" OPENAI GPT MODELS ")
print("=" * 80)
print()

client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
try:
    openai_models = client.models.list()
    gpt_models = [m for m in openai_models.data if 'gpt' in m.id.lower()]
    
    for m in sorted(gpt_models, key=lambda x: x.id, reverse=True)[:20]:  # Top 20
        print(f"Model: {m.id}")
        print(f"  Created: {m.created}")
        print(f"  Owned by: {m.owned_by}")
        print()
except Exception as e:
    print(f"Error listing OpenAI models: {e}")
    print()

# ============================================================================
# ANTHROPIC CLAUDE MODELS
# ============================================================================
print("=" * 80)
print(" ANTHROPIC CLAUDE MODELS ")
print("=" * 80)
print()

# Anthropic doesn't have a list_models API, so we'll document known models
claude_models = [
    {
        "id": "claude-sonnet-4-20250514",
        "name": "Claude Sonnet 4",
        "release": "May 2025",
        "description": "Most advanced Claude model. Best for complex reasoning, coding, and analysis."
    },
    {
        "id": "claude-3-5-sonnet-20241022",
        "name": "Claude 3.5 Sonnet",
        "release": "October 2024",
        "description": "Previous generation flagship. Strong reasoning and coding capabilities."
    },
    {
        "id": "claude-3-5-haiku-20241022",
        "name": "Claude 3.5 Haiku",
        "release": "October 2024",
        "description": "Fast, cost-effective model. Good for simple tasks and prompt refinement."
    },
    {
        "id": "claude-3-opus-20240229",
        "name": "Claude 3 Opus",
        "release": "February 2024",
        "description": "Previous flagship. Strong analytical capabilities."
    }
]

for model in claude_models:
    print(f"Model: {model['id']}")
    print(f"  Name: {model['name']}")
    print(f"  Release: {model['release']}")
    print(f"  Description: {model['description']}")
    print()

print("=" * 80)
print(" INVENTORY COMPLETE ")
print("=" * 80)
