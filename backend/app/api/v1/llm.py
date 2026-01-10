"""
API endpoints for LLM management and testing.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.llm.base import LLMRequest, TaskComplexity
from app.llm.cost_tracker import cost_tracker
from app.llm.router import router as llm_router

router = APIRouter(prefix="/llm", tags=["llm"])


class GenerateRequest(BaseModel):
    """Request for LLM generation."""

    prompt: str
    system_prompt: str | None = None
    max_tokens: int = 1024
    temperature: float = 0.7
    complexity: str = "medium"  # low, medium, high
    task_type: str | None = None
    project_id: str | None = None


class GenerateResponse(BaseModel):
    """Response from LLM generation."""

    content: str
    provider: str
    model: str
    tokens_input: int
    tokens_output: int
    cost: float
    latency_ms: float
    success: bool
    error_message: str | None = None


@router.post("/generate", response_model=GenerateResponse)
async def generate_text(request: GenerateRequest):
    """
    Generate text using the LLM router.
    Automatically selects the optimal provider based on complexity.
    """
    # Map complexity string to enum
    complexity_map = {
        "low": TaskComplexity.LOW,
        "medium": TaskComplexity.MEDIUM,
        "high": TaskComplexity.HIGH,
    }
    complexity = complexity_map.get(request.complexity.lower(), TaskComplexity.MEDIUM)

    # Create LLM request
    llm_request = LLMRequest(
        prompt=request.prompt,
        system_prompt=request.system_prompt,
        max_tokens=request.max_tokens,
        temperature=request.temperature,
    )

    # Route and execute
    response = await llm_router.route(
        request=llm_request, complexity=complexity, task_type=request.task_type
    )

    # Track usage
    if request.project_id and response.success:
        await cost_tracker.track_usage(
            response=response,
            project_id=request.project_id,
            request_type=request.task_type or "api_call",
        )

    return GenerateResponse(
        content=response.content,
        provider=response.provider.value,
        model=response.model,
        tokens_input=response.tokens_input,
        tokens_output=response.tokens_output,
        cost=response.cost,
        latency_ms=response.latency_ms,
        success=response.success,
        error_message=response.error_message,
    )


@router.get("/providers")
async def get_providers():
    """Get information about available LLM providers."""
    # Check all providers
    await llm_router.check_all_providers()

    # Get stats
    stats = llm_router.get_provider_stats()

    return stats


@router.get("/cost/{project_id}")
async def get_project_costs(project_id: str):
    """Get cost summary for a project."""
    try:
        summary = await cost_tracker.get_cost_summary(project_id)
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_usage_stats(project_id: str | None = None):
    """Get usage statistics across all providers."""
    try:
        stats = await cost_tracker.get_provider_usage_stats(project_id)
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/test/{provider}")
async def test_provider(provider: str):
    """
    Test a specific LLM provider with a simple request.

    Args:
        provider: Provider name (ollama, gemini, claude)

    Returns:
        Test result with success status and details
    """
    from app.llm.base import LLMProvider

    # Map provider string to enum
    provider_map = {
        "ollama": LLMProvider.OLLAMA,
        "gemini": LLMProvider.GEMINI,
        "claude": LLMProvider.CLAUDE,
    }

    if provider.lower() not in provider_map:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid provider. Must be one of: {list(provider_map.keys())}"
        )

    provider_enum = provider_map[provider.lower()]

    # Check if provider exists
    if provider_enum not in llm_router.providers:
        return {
            "success": False,
            "provider": provider,
            "message": f"{provider} is not configured. Please add API key in .env file.",
            "available": False,
        }

    # Test the provider
    client = llm_router.providers[provider_enum]

    try:
        # Check availability first
        available = await client.check_availability()

        if not available:
            return {
                "success": False,
                "provider": provider,
                "message": f"{provider} is configured but not available. Check connection and API key.",
                "available": False,
            }

        # Try a simple generation
        test_request = LLMRequest(
            prompt="Say 'Hello' in one word",
            max_tokens=10,
            temperature=0.0,
        )

        response = await client.generate(test_request)

        if response.success:
            return {
                "success": True,
                "provider": provider,
                "model": response.model,
                "message": f"{provider} is working correctly!",
                "available": True,
                "test_response": response.content[:50],  # First 50 chars
                "latency_ms": response.latency_ms,
            }
        else:
            return {
                "success": False,
                "provider": provider,
                "message": f"{provider} test failed: {response.error_message}",
                "available": False,
                "error": response.error_message,
            }

    except Exception as e:
        return {
            "success": False,
            "provider": provider,
            "message": f"{provider} test error: {str(e)}",
            "available": False,
            "error": str(e),
        }
