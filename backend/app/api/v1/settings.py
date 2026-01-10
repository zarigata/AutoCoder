"""
API endpoints for application settings.
"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import settings

router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsResponse(BaseModel):
    """Application settings response."""

    ollama_configured: bool
    gemini_configured: bool
    claude_configured: bool
    workspace_root: str
    prefer_local_models: bool


@router.get("/", response_model=SettingsResponse)
async def get_settings():
    """Get application settings and provider configuration status."""
    return SettingsResponse(
        ollama_configured=True,  # Ollama is always available (local)
        gemini_configured=bool(settings.google_api_key and settings.google_api_key != "your_gemini_api_key_here"),
        claude_configured=bool(settings.anthropic_api_key and settings.anthropic_api_key != "your_claude_api_key_here"),
        workspace_root=settings.WORKSPACE_ROOT,
        prefer_local_models=settings.prefer_local_models,
    )
