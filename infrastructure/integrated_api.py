#!/usr/bin/env python3
"""
Integrated API - Connects Docker, File Manager, and Decisive Loop
Provides unified endpoints for the UI
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import asyncio
import uuid
import logging

from infrastructure.docker_manager import DockerManager
from infrastructure.enhanced_file_manager import EnhancedFileManager
from infrastructure.decisive_agent_loop import DecisiveAgentLoop

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v2", tags=["Enhanced System"])

# Initialize managers
file_manager = EnhancedFileManager()
docker_manager = DockerManager()
active_loops: Dict[str, DecisiveAgentLoop] = {}


# ============================================================================
# Request/Response Models
# ============================================================================

class CreateProjectRequest(BaseModel):
    name: str
    language: str = "python"
    enable_docker: bool = True
    enable_ui_preview: bool = False


class ExecuteTaskRequest(BaseModel):
    project_id: str
    task_description: str
    use_decisive_loop: bool = True
    max_iterations: int = 50


class CreateFilesRequest(BaseModel):
    project_id: str
    files: List[Dict[str, str]]


class ExecuteCommandRequest(BaseModel):
    project_id: str
    command: str
    timeout: int = 30


# ============================================================================
# Project Management Endpoints
# ============================================================================

@router.post("/projects/create")
async def create_project(request: CreateProjectRequest):
    """Create a new isolated project workspace with optional Docker container"""
    
    try:
        project_id = str(uuid.uuid4())
        
        # Create workspace using enhanced file manager
        workspace = file_manager.create_project_workspace(
            project_id=project_id,
            project_name=request.name,
            language=request.language
        )
        
        # Create Docker container if enabled
        container_info = None
        if request.enable_docker and docker_manager.is_available():
            try:
                container_info = await docker_manager.create_project_container(
                    project_id=project_id,
                    project_name=request.name,
                    language=request.language,
                    expose_ui=request.enable_ui_preview
                )
            except Exception as e:
                logger.warning(f"Docker container creation failed: {e}")
        
        return {
            "success": True,
            "project_id": project_id,
            "workspace": workspace.to_dict(),
            "container": {
                "enabled": container_info is not None,
                "status": container_info.status.value if container_info else None,
                "preview_url": container_info.preview_url if container_info else None,
                "ports": container_info.ports if container_info else {}
            } if request.enable_docker else None
        }
        
    except Exception as e:
        logger.error(f"Project creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects/list")
async def list_projects():
    """List all projects with their status"""
    
    projects = file_manager.get_all_projects()
    containers = docker_manager.get_all_containers()
    
    # Merge project and container info
    for project in projects:
        project_id = project["project_id"]
        if project_id in containers:
            container = containers[project_id]
            project["container"] = {
                "status": container.status.value,
                "preview_url": container.preview_url,
                "ports": container.ports
            }
    
    return {
        "success": True,
        "projects": projects,
        "total": len(projects)
    }


@router.get("/projects/{project_id}")
async def get_project_details(project_id: str):
    """Get detailed project information"""
    
    project_info = file_manager.get_project_info(project_id)
    
    if not project_info:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Add container info if available
    containers = docker_manager.get_all_containers()
    if project_id in containers:
        container = containers[project_id]
        project_info["container"] = {
            "status": container.status.value,
            "preview_url": container.preview_url,
            "ports": container.ports,
            "workspace_path": container.workspace_path
        }
    
    return {
        "success": True,
        "project": project_info
    }


@router.delete("/projects/{project_id}")
async def delete_project(project_id: str):
    """Delete project workspace and container"""
    
    # Stop and remove container
    if project_id in docker_manager.get_all_containers():
        await docker_manager.stop_container(project_id)
    
    # Delete workspace
    success = file_manager.delete_project(project_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return {
        "success": True,
        "message": "Project deleted successfully"
    }


# ============================================================================
# File Operations Endpoints
# ============================================================================

@router.post("/files/create")
async def create_files(request: CreateFilesRequest):
    """Create multiple files in project workspace"""
    
    result = file_manager.create_multiple_files(
        project_id=request.project_id,
        files=request.files
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result)
    
    return {
        "success": True,
        "result": result
    }


@router.get("/files/list/{project_id}")
async def list_project_files(project_id: str):
    """List all files in project"""
    
    files = file_manager.list_project_files(project_id)
    
    return {
        "success": True,
        "files": files,
        "total": len(files)
    }


@router.get("/files/read/{project_id}/{file_path:path}")
async def read_file(project_id: str, file_path: str):
    """Read file content"""
    
    content = file_manager.read_file(project_id, file_path)
    
    if content is None:
        raise HTTPException(status_code=404, detail="File not found")
    
    return {
        "success": True,
        "content": content,
        "path": file_path
    }


@router.post("/files/verify/{project_id}")
async def verify_project_files(project_id: str):
    """Verify all files in project exist and are valid"""
    
    verification = file_manager.verify_project_integrity(project_id)
    
    return {
        "success": True,
        "verification": verification
    }


# ============================================================================
# Docker Container Endpoints
# ============================================================================

@router.post("/docker/execute")
async def execute_in_container(request: ExecuteCommandRequest):
    """Execute command in project's Docker container"""
    
    if not docker_manager.is_available():
        raise HTTPException(status_code=503, detail="Docker is not available")
    
    result = await docker_manager.execute_in_container(
        project_id=request.project_id,
        command=request.command,
        timeout=request.timeout
    )
    
    return {
        "success": result["success"],
        "result": result
    }


@router.post("/docker/run-tests/{project_id}")
async def run_tests(project_id: str):
    """Run tests in Docker container"""
    
    if not docker_manager.is_available():
        raise HTTPException(status_code=503, detail="Docker is not available")
    
    result = await docker_manager.run_tests_in_container(project_id)
    
    return {
        "success": result.get("success", False),
        "result": result
    }


@router.post("/docker/start-preview/{project_id}")
async def start_ui_preview(project_id: str, command: Optional[str] = None):
    """Start UI preview server in container"""
    
    if not docker_manager.is_available():
        raise HTTPException(status_code=503, detail="Docker is not available")
    
    try:
        preview_url = await docker_manager.start_ui_preview(project_id, command)
        
        return {
            "success": True,
            "preview_url": preview_url
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/docker/logs/{project_id}")
async def get_container_logs(project_id: str, tail: int = 100):
    """Get container logs"""
    
    if not docker_manager.is_available():
        raise HTTPException(status_code=503, detail="Docker is not available")
    
    logs = await docker_manager.get_container_logs(project_id, tail)
    
    return {
        "success": True,
        "logs": logs
    }


@router.get("/docker/status")
async def docker_status():
    """Check Docker availability and status"""
    
    return {
        "available": docker_manager.is_available(),
        "containers": len(docker_manager.get_all_containers())
    }


# ============================================================================
# Decisive Agent Loop Endpoints
# ============================================================================

@router.post("/loop/start")
async def start_decisive_loop(request: ExecuteTaskRequest):
    """Start decisive agent loop for task execution"""
    
    # Create loop instance
    loop = DecisiveAgentLoop(
        file_manager=file_manager,
        docker_manager=docker_manager if docker_manager.is_available() else None,
        max_iterations=request.max_iterations
    )
    
    loop_id = str(uuid.uuid4())
    active_loops[loop_id] = loop
    
    # This will be called by the main autocoder.py with LLM function
    return {
        "success": True,
        "loop_id": loop_id,
        "message": "Loop created. Use /loop/execute to run with LLM."
    }


@router.get("/loop/status/{loop_id}")
async def get_loop_status(loop_id: str):
    """Get current status of agent loop"""
    
    loop = active_loops.get(loop_id)
    
    if not loop:
        raise HTTPException(status_code=404, detail="Loop not found")
    
    return {
        "success": True,
        "status": loop.get_status()
    }


@router.delete("/loop/stop/{loop_id}")
async def stop_loop(loop_id: str):
    """Stop active agent loop"""
    
    if loop_id in active_loops:
        del active_loops[loop_id]
        return {
            "success": True,
            "message": "Loop stopped"
        }
    
    raise HTTPException(status_code=404, detail="Loop not found")


# ============================================================================
# System Status Endpoint
# ============================================================================

@router.get("/system/status")
async def system_status():
    """Get overall system status"""
    
    return {
        "success": True,
        "system": {
            "file_manager": {
                "active": True,
                "projects": len(file_manager.get_all_projects())
            },
            "docker": {
                "available": docker_manager.is_available(),
                "containers": len(docker_manager.get_all_containers())
            },
            "loops": {
                "active": len(active_loops)
            }
        }
    }


# Export for use in main app
def get_router():
    return router


def get_managers():
    """Get manager instances for use in main app"""
    return {
        "file_manager": file_manager,
        "docker_manager": docker_manager,
        "active_loops": active_loops
    }
