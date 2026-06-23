"""
API routes for LLM configuration and settings.

Provides user-facing endpoints for:
- Listing available LLMs
- Getting/setting user preferences
- Reloading admin config
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session

from ..services.llm_service import get_llm_service, reload_llm_config
from ..db import get_session

router = APIRouter(prefix="/llm", tags=["llm"])


class LLMResponse(BaseModel):
    """LLM model information for frontend."""
    model_config = {"protected_namespaces": ()}  # Allow model_ fields
    
    id: str
    provider: str
    model_name: str
    display_name: str
    description: str = ""
    cost_per_1k_input: float = 0
    cost_per_1k_output: float = 0
    max_output_tokens: int = 8192
    supports_streaming: bool = True
    modes: List[str] = []
    default_for: List[str] = []


class LLMListResponse(BaseModel):
    """List of available LLMs."""
    models: List[LLMResponse]
    default_model_id: Optional[str]


class UserLLMPreference(BaseModel):
    """User's LLM preferences."""
    primary_model_id: str
    fallback_model_id: Optional[str] = None


@router.get("/content-generation", response_model=LLMListResponse)
def list_content_generation_models():
    """
    Get list of available content generation LLMs.
    
    Returns enabled models sorted by sort_order.
    Used for LLM selection dropdown in settings.
    """
    llm_service = get_llm_service()
    models = llm_service.get_content_generation_models(enabled_only=True)
    
    default_model = llm_service.get_default_content_model()
    default_model_id = default_model.id if default_model else None
    
    return LLMListResponse(
        models=[LLMResponse(**m.to_dict()) for m in models],
        default_model_id=default_model_id
    )


@router.get("/writing-assist", response_model=LLMListResponse)
def list_writing_assist_models():
    """
    Get list of available writing assist LLMs.
    
    Returns enabled models sorted by sort_order.
    Used for LLM selection dropdown in Writing Assist mode.
    Default: Claude Haiku 3.5 (fast, cost-effective for formatting tasks).
    """
    llm_service = get_llm_service()
    models = llm_service.get_writing_assist_models(enabled_only=True)
    
    default_model = llm_service.get_default_writing_assist_model()
    default_model_id = default_model.id if default_model else None
    
    return LLMListResponse(
        models=[LLMResponse(**m.to_dict()) for m in models],
        default_model_id=default_model_id
    )


@router.get("/prompt-refinement")
def get_prompt_refinement_model():
    """
    Get the prompt refinement model (for display purposes).
    
    This is auto-selected and not user-configurable.
    """
    llm_service = get_llm_service()
    model = llm_service.get_prompt_refinement_model()
    
    if not model:
        raise HTTPException(400, "No prompt refinement model configured")
    
    return LLMResponse(**model.to_dict())


@router.post("/reload-config")
def reload_config():
    """
    Reload LLM configuration from JSON file.
    
    Admin endpoint - call after updating llm_models.json.
    No authentication required for MVP (add later).
    """
    try:
        reload_llm_config()
        return {"success": True, "message": "LLM configuration reloaded"}
    except Exception as e:
        raise HTTPException(500, f"Failed to reload config: {str(e)}")


@router.get("/preferences")
def get_user_preferences():
    """
    Get user's LLM preferences.
    
    For MVP: Returns from localStorage (frontend handles persistence).
    Future: Store in database with user_id.
    """
    # For now, just return default model
    # Frontend will manage preferences in localStorage
    llm_service = get_llm_service()
    default_model = llm_service.get_default_content_model()
    
    if not default_model:
        raise HTTPException(400, "No default model configured")
    
    return UserLLMPreference(
        primary_model_id=default_model.id,
        fallback_model_id=None
    )


@router.post("/preferences")
def set_user_preferences(preferences: UserLLMPreference):
    """
    Set user's LLM preferences.
    
    For MVP: Frontend saves to localStorage.
    Future: Save to database with user_id.
    """
    # Validate model exists
    llm_service = get_llm_service()
    primary_model = llm_service.get_model_by_id(preferences.primary_model_id)
    
    if not primary_model:
        raise HTTPException(404, f"Model not found: {preferences.primary_model_id}")
    
    # Validate fallback if provided
    if preferences.fallback_model_id:
        fallback_model = llm_service.get_model_by_id(preferences.fallback_model_id)
        if not fallback_model:
            raise HTTPException(400, f"Invalid fallback model: {preferences.fallback_model_id}")
    
    # For MVP, just return success (frontend handles storage)
    return {
        "success": True,
        "message": "Preferences validated (frontend stores in localStorage)"
    }
