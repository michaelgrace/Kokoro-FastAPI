"""LLM Client - Unified interface for Anthropic, Google, and OpenAI LLMs."""
from __future__ import annotations
import os
import time
from typing import Any
from anthropic import Anthropic
from google import genai
from openai import OpenAI


class LLMClient:
    """Unified client for multiple LLM providers."""
    
    def __init__(self):
        """Initialize API clients for all providers."""
        # Anthropic (Claude)
        self.anthropic_client = Anthropic(
            api_key=os.getenv("ANTHROPIC_API_KEY")
        )
        
        # Google (Gemini)
        self.google_client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        
        # OpenAI (GPT)
        self.openai_client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )
    
    def generate_content(
        self,
        provider: str,
        model_name: str,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4000,
        temperature: float = 0.7
    ) -> dict[str, Any]:
        """Generate content using specified LLM.
        
        Args:
            provider: 'anthropic', 'google', or 'openai'
            model_name: Model identifier (e.g., 'claude-3.5-sonnet')
            system_prompt: System instructions
            user_prompt: User request
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0-1)
            
        Returns:
            Dict with: content, input_tokens, output_tokens, cost_usd
        """
        start_time = time.time()
        
        if provider == "anthropic":
            result = self._generate_anthropic(
                model_name, system_prompt, user_prompt, max_tokens, temperature
            )
        elif provider == "google":
            result = self._generate_google(
                model_name, system_prompt, user_prompt, max_tokens, temperature
            )
        elif provider == "openai":
            result = self._generate_openai(
                model_name, system_prompt, user_prompt, max_tokens, temperature
            )
        else:
            raise ValueError(f"Unknown provider: {provider}")
        
        result["duration_seconds"] = round(time.time() - start_time, 2)
        return result
    
    def _generate_anthropic(
        self,
        model_name: str,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        temperature: float
    ) -> dict[str, Any]:
        """Generate content using Anthropic Claude."""
        try:
            message = self.anthropic_client.messages.create(
                model=model_name,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            content = message.content[0].text
            input_tokens = message.usage.input_tokens
            output_tokens = message.usage.output_tokens
            
            return {
                "content": content,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "finish_reason": message.stop_reason
            }
            
        except Exception as e:
            raise RuntimeError(f"Anthropic API error: {str(e)}")
    
    def _generate_google(
        self,
        model_name: str,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        temperature: float
    ) -> dict[str, Any]:
        """Generate content using Google Gemini."""
        try:
            # Combine system and user prompt for Gemini
            full_prompt = f"{system_prompt}\n\n{user_prompt}"
            
            response = self.google_client.models.generate_content(
                model=model_name,
                contents=full_prompt,
                config=genai.types.GenerateContentConfig(
                    max_output_tokens=max_tokens,
                    temperature=temperature,
                ),
            )

            content = response.text or ""

            usage = getattr(response, "usage_metadata", None)
            input_tokens = getattr(usage, "prompt_token_count", 0) or 0
            output_tokens = getattr(usage, "candidates_token_count", 0) or 0

            finish_reason = None
            candidates = getattr(response, "candidates", None) or []
            if candidates:
                finish_reason = getattr(candidates[0], "finish_reason", None)
                if hasattr(finish_reason, "name"):
                    finish_reason = finish_reason.name

            return {
                "content": content,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "finish_reason": finish_reason,
            }
            
        except Exception as e:
            raise RuntimeError(f"Google API error: {str(e)}")
    
    def _generate_openai(
        self,
        model_name: str,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        temperature: float
    ) -> dict[str, Any]:
        """Generate content using OpenAI GPT."""
        try:
            # GPT-5+ models use max_completion_tokens instead of max_tokens
            params = {
                "model": model_name,
                "temperature": temperature,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            }
            
            # Use max_completion_tokens for GPT-5+ models, max_tokens for older models
            if "gpt-5" in model_name.lower() or "gpt-4o-realtime" in model_name.lower():
                params["max_completion_tokens"] = max_tokens
            else:
                params["max_tokens"] = max_tokens
            
            response = self.openai_client.chat.completions.create(**params)
            
            content = response.choices[0].message.content
            input_tokens = response.usage.prompt_tokens
            output_tokens = response.usage.completion_tokens
            
            return {
                "content": content,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "finish_reason": response.choices[0].finish_reason
            }
            
        except Exception as e:
            raise RuntimeError(f"OpenAI API error: {str(e)}")
    
    def calculate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        cost_per_1k_input: float,
        cost_per_1k_output: float
    ) -> float:
        """Calculate cost in USD based on token usage and pricing.
        
        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            cost_per_1k_input: Cost per 1K input tokens
            cost_per_1k_output: Cost per 1K output tokens
            
        Returns:
            Total cost in USD
        """
        input_cost = (input_tokens / 1_000) * cost_per_1k_input
        output_cost = (output_tokens / 1_000) * cost_per_1k_output
        return round(input_cost + output_cost, 6)


# Singleton instance
_llm_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """Get singleton LLMClient instance."""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
