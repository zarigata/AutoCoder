"""
Project management API routes.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List

router = APIRouter(prefix="/api/projects", tags=["projects"])


class CreateProjectRequest(BaseModel):
    name: str
    description: Optional[str] = None
    tags: Optional[List[str]] = None


class UpdateProjectRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None


class FileOperationRequest(BaseModel):
    project_id: str
    action: str  # create, read, update, delete, list
    filename: Optional[str] = None
    content: Optional[str] = None
    subdir: Optional[str] = None


@router.post("/create")
async def create_project(request: CreateProjectRequest):
    """Create a new project with its own folder."""
    from autocoder.server.main import project_manager
    
    if not project_manager:
        raise HTTPException(status_code=500, detail="Project manager not initialized")
    
    try:
        metadata = project_manager.create_project(
            name=request.name,
            description=request.description,
            tags=request.tags
        )
        
        return {
            "status": "success",
            "project": metadata.model_dump()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_projects():
    """List all projects."""
    from autocoder.server.main import project_manager
    
    if not project_manager:
        raise HTTPException(status_code=500, detail="Project manager not initialized")
    
    projects = project_manager.list_projects()
    
    return {
        "status": "success",
        "projects": [p.model_dump() for p in projects],
        "count": len(projects)
    }


@router.get("/{project_id}")
async def get_project(project_id: str):
    """Get project details."""
    from autocoder.server.main import project_manager
    
    if not project_manager:
        raise HTTPException(status_code=500, detail="Project manager not initialized")
    
    metadata = project_manager.get_project(project_id)
    
    if not metadata:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return {
        "status": "success",
        "project": metadata.model_dump()
    }


@router.put("/{project_id}")
async def update_project(project_id: str, request: UpdateProjectRequest):
    """Update project metadata."""
    from autocoder.server.main import project_manager
    
    if not project_manager:
        raise HTTPException(status_code=500, detail="Project manager not initialized")
    
    metadata = project_manager.update_project(
        project_id=project_id,
        name=request.name,
        description=request.description,
        tags=request.tags
    )
    
    if not metadata:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return {
        "status": "success",
        "project": metadata.model_dump()
    }


@router.delete("/{project_id}")
async def delete_project(project_id: str):
    """Delete a project and its folder."""
    from autocoder.server.main import project_manager
    
    if not project_manager:
        raise HTTPException(status_code=500, detail="Project manager not initialized")
    
    success = project_manager.delete_project(project_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return {
        "status": "success",
        "message": "Project deleted"
    }


@router.get("/search/{query}")
async def search_projects(query: str):
    """Search projects by name, description, or tags."""
    from autocoder.server.main import project_manager
    
    if not project_manager:
        raise HTTPException(status_code=500, detail="Project manager not initialized")
    
    results = project_manager.search_projects(query)
    
    return {
        "status": "success",
        "projects": [p.model_dump() for p in results],
        "count": len(results)
    }


@router.post("/files")
async def manage_file(request: FileOperationRequest):
    """Perform file operations within a project."""
    from autocoder.server.main import file_manager_agent
    
    if not file_manager_agent:
        raise HTTPException(status_code=500, detail="File manager not initialized")
    
    context = {
        "project_id": request.project_id,
        "action": request.action,
        "filename": request.filename,
        "content": request.content,
        "subdir": request.subdir
    }
    
    result = await file_manager_agent.execute(
        task=f"Perform {request.action} operation",
        context=context
    )
    
    if result.status.value == "failed":
        raise HTTPException(status_code=400, detail=result.error)
    
    return {
        "status": "success",
        "result": result.output
    }
