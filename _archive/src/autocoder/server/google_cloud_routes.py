"""
API routes for Google Cloud Platform integrations.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List

router = APIRouter(prefix="/api/google-cloud", tags=["google-cloud"])


class VertexAIRequest(BaseModel):
    """Request for Vertex AI generation."""
    prompt: str
    model: str = "gemini-pro"
    temperature: float = 0.7
    max_tokens: int = 2048


class CodeyRequest(BaseModel):
    """Request for Codey code generation."""
    prompt: str
    model: str = "code-bison"
    temperature: float = 0.2
    max_tokens: int = 2048


class CloudRunDeployRequest(BaseModel):
    """Request to deploy to Cloud Run."""
    code_path: str
    service_name: str
    region: str = "us-central1"


@router.get("/status")
async def get_google_cloud_status():
    """Get status of Google Cloud integrations."""
    from autocoder.server.main import vertex_ai, codey, cloud_code
    
    status = {
        "vertex_ai": {
            "available": vertex_ai is not None,
            "healthy": await vertex_ai.health_check() if vertex_ai else False
        },
        "codey": {
            "available": codey is not None,
            "healthy": await codey.health_check() if codey else False
        },
        "cloud_code": {
            "available": cloud_code is not None,
            "gcloud_cli": cloud_code.gcloud_path if cloud_code else None,
            "authenticated": await cloud_code.is_authenticated() if cloud_code else False,
            "active_project": await cloud_code.get_active_project() if cloud_code else None
        }
    }
    
    return {
        "status": "success",
        "integrations": status
    }


@router.post("/vertex-ai/generate")
async def generate_with_vertex_ai(request: VertexAIRequest):
    """Generate response using Vertex AI."""
    from autocoder.server.main import vertex_ai
    from autocoder.llm.base import Message
    
    if not vertex_ai:
        raise HTTPException(status_code=503, detail="Vertex AI not initialized")
    
    try:
        messages = [Message(role="user", content=request.prompt)]
        
        response = await vertex_ai.generate(
            messages=messages,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens
        )
        
        return {
            "status": "success",
            "response": response.content,
            "model": response.model,
            "usage": response.usage
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/codey/generate")
async def generate_with_codey(request: CodeyRequest):
    """Generate code using Codey models."""
    from autocoder.server.main import codey
    from autocoder.llm.base import Message
    
    if not codey:
        raise HTTPException(status_code=503, detail="Codey not initialized")
    
    try:
        messages = [Message(role="user", content=request.prompt)]
        
        response = await codey.generate(
            messages=messages,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens
        )
        
        return {
            "status": "success",
            "code": response.content,
            "model": response.model,
            "usage": response.usage
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models")
async def list_google_cloud_models():
    """List available Google Cloud AI models."""
    from autocoder.server.main import cloud_code
    
    if not cloud_code:
        raise HTTPException(status_code=503, detail="Cloud Code integration not initialized")
    
    try:
        models = await cloud_code.list_available_models()
        
        return {
            "status": "success",
            "models": models,
            "total": len(models)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cloud-run/deploy")
async def deploy_to_cloud_run(request: CloudRunDeployRequest):
    """Deploy generated code to Google Cloud Run."""
    from autocoder.server.main import cloud_code
    
    if not cloud_code:
        raise HTTPException(status_code=503, detail="Cloud Code integration not initialized")
    
    try:
        result = await cloud_code.deploy_to_cloud_run(
            code_path=request.code_path,
            service_name=request.service_name,
            region=request.region
        )
        
        return {
            "status": "success",
            "deployment": result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/project")
async def get_active_project():
    """Get the active Google Cloud project."""
    from autocoder.server.main import cloud_code
    
    if not cloud_code:
        raise HTTPException(status_code=503, detail="Cloud Code integration not initialized")
    
    try:
        project = await cloud_code.get_active_project()
        authenticated = await cloud_code.is_authenticated()
        
        return {
            "status": "success",
            "project": project,
            "authenticated": authenticated
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
