"""List all available models"""
import google.generativeai as genai
import os

genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))
models = [m for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]

print("GOOGLE GEMINI MODELS")
print("=" * 80)
for m in sorted(models, key=lambda x: x.name, reverse=True):
    print(f"\n{m.name}")
    print(f"  Display: {m.display_name}")
    if m.description:
        desc = m.description.replace('\n', ' ')[:200]
        print(f"  Description: {desc}")
