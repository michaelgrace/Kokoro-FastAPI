"""List available Gemini models from Google API."""
import google.generativeai as genai
import os

# Configure with your API key
genai.configure(api_key=os.getenv("GOOGLE_API_KEY", "AIzaSyDr8RmTqXmroyXY5BAuQ6H8ng3blcd0p3s"))

print("Available Gemini Models:\n")
print("=" * 80)

for model in genai.list_models():
    if 'generateContent' in model.supported_generation_methods:
        print(f"\nModel: {model.name}")
        print(f"  Display Name: {model.display_name}")
        print(f"  Description: {model.description[:100] if model.description else 'N/A'}...")
        print(f"  Supported Methods: {', '.join(model.supported_generation_methods)}")
