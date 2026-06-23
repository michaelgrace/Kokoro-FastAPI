"""
LLM service for loading and managing language models.

Loads configurations from llm_models.json (admin-managed).
Unified architecture: single models array with modes and default_for attributes.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

from ..utils.admin_config import resolve_admin_config_path

# Admin-managed config (prod mounts packages/composer/config -> /app/config)
LLM_CONFIG_FILE = resolve_admin_config_path("llm_models.json")


class LLMConfig:
    """LLM configuration loaded from JSON."""
    
    def __init__(self, data: Dict):
        self.id = data["id"]
        self.provider = data["provider"]
        self.model_name = data["model_name"]
        self.display_name = data["display_name"]
        self.description = data.get("description", "")
        self.context_window = data.get("context_window", 0)
        self.max_output_tokens = data.get("max_output_tokens", 8192)
        self.supports_streaming = data.get("supports_streaming", True)
        self.supports_vision = data.get("supports_vision", False)
        self.cost_per_1k_input = data.get("cost_per_1k_input", 0)
        self.cost_per_1k_output = data.get("cost_per_1k_output", 0)
        self.modes = data.get("modes", [])
        self.default_for = data.get("default_for", [])
        self.sort_order = data.get("sort_order", 999)
        
        # Derive API key env from provider
        provider_keys = {
            "google": "GOOGLE_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "openai": "OPENAI_API_KEY"
        }
        self.api_key_env = provider_keys.get(self.provider, "")
    
    def get_api_key(self) -> Optional[str]:
        """Get API key from environment variable."""
        return os.getenv(self.api_key_env)
    
    def calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost in USD for token usage."""
        input_cost = (input_tokens / 1_000) * self.cost_per_1k_input
        output_cost = (output_tokens / 1_000) * self.cost_per_1k_output
        return round(input_cost + output_cost, 6)
    
    def is_default_for(self, mode: str) -> bool:
        """Check if this model is the default for a specific mode."""
        return mode in self.default_for
    
    def supports_mode(self, mode: str) -> bool:
        """Check if this model supports a specific mode."""
        return mode in self.modes
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "provider": self.provider,
            "model_name": self.model_name,
            "display_name": self.display_name,
            "description": self.description,
            "cost_per_1k_input": self.cost_per_1k_input,
            "cost_per_1k_output": self.cost_per_1k_output,
            "max_output_tokens": self.max_output_tokens,
            "supports_streaming": self.supports_streaming,
            "modes": self.modes,
            "default_for": self.default_for
        }


class LLMService:
    """Service for managing LLM configurations."""
    
    def __init__(self):
        self._config: Optional[Dict] = None
        self._models: List[LLMConfig] = []
        self._load_config()
    
    def _load_config(self):
        """Load LLM configurations from JSON file."""
        try:
            with open(LLM_CONFIG_FILE, 'r') as f:
                self._config = json.load(f)
            
            # Parse unified models array
            self._models = [
                LLMConfig(model_data)
                for model_data in self._config.get("models", [])
            ]
            
            # Log mode counts
            modes = ["content_generation", "writing_assist", "prompt_refinement", "kb_chat"]
            for mode in modes:
                count = len([m for m in self._models if m.supports_mode(mode)])
                default = next((m.id for m in self._models if m.is_default_for(mode)), "none")
                print(f"✅ {mode}: {count} models (default: {default})")
            
        except FileNotFoundError:
            print(f"❌ LLM config file not found: {LLM_CONFIG_FILE}")
            self._config = {}
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON in LLM config file: {e}")
            self._config = {}
    
    def reload_config(self):
        """Reload configuration from file (for admin updates)."""
        self._load_config()
    
    def get_models_for_mode(self, mode: str) -> List[LLMConfig]:
        """Get all models that support a specific mode, sorted by sort_order."""
        models = [m for m in self._models if m.supports_mode(mode)]
        return sorted(models, key=lambda m: m.sort_order)
    
    def get_default_for_mode(self, mode: str) -> Optional[LLMConfig]:
        """Get the default model for a specific mode."""
        for model in self._models:
            if model.is_default_for(mode):
                return model
        # Fallback to first model that supports the mode
        models = self.get_models_for_mode(mode)
        return models[0] if models else None
    
    def get_content_generation_models(self, enabled_only: bool = True) -> List[LLMConfig]:
        """Get list of content generation models."""
        return self.get_models_for_mode("content_generation")
    
    def get_prompt_refinement_model(self) -> Optional[LLMConfig]:
        """Get the default prompt refinement model."""
        return self.get_default_for_mode("prompt_refinement")
    
    def get_kb_chat_model(self) -> Optional[LLMConfig]:
        """Get the default KB chat model."""
        return self.get_default_for_mode("kb_chat")
    
    def get_writing_assist_models(self, enabled_only: bool = True) -> List[LLMConfig]:
        """Get list of writing assist models."""
        return self.get_models_for_mode("writing_assist")
    
    def get_writing_assist_model(self) -> Optional[LLMConfig]:
        """Get the default writing assist model."""
        return self.get_default_for_mode("writing_assist")
    
    def get_default_writing_assist_model(self) -> Optional[LLMConfig]:
        """Get the default writing assist model."""
        return self.get_default_for_mode("writing_assist")
    
    def get_model_by_id(self, model_id: str) -> Optional[LLMConfig]:
        """Get specific model by ID."""
        for model in self._models:
            if model.id == model_id:
                return model
        return None
    
    def get_default_content_model(self) -> Optional[LLMConfig]:
        """Get the default content generation model."""
        return self.get_default_for_mode("content_generation")


# Global service instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get or create LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service


def reload_llm_config():
    """Reload LLM configuration (for admin updates)."""
    global _llm_service
    if _llm_service:
        _llm_service.reload_config()
