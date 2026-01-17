"""
Endless Mode API Endpoints

Provides REST API for the revolutionary Endless Mode feature
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict
import asyncio
import json

router = APIRouter(prefix="/api/endless", tags=["endless-mode"])

# Store active endless mode sessions
active_sessions: Dict[str, "EndlessModeAgent"] = {}

class StartEndlessModeRequest(BaseModel):
    project_id: str
    task: str
    quality_threshold: Optional[float] = 9.5

class EndlessModeStatus(BaseModel):
    active: bool
    iteration: int
    improvements_made: int
    quality_score: float
    average_quality: float

@router.post("/start")
async def start_endless_mode(request: StartEndlessModeRequest):
    """
    Start Endless Mode for a project
    
    The AI will:
    1. Create initial implementation
    2. Continuously analyze and improve
    3. Never stop until manually stopped
    4. Always find ways to make it better
    """
    from infrastructure.endless_mode_agent import EndlessModeAgent
    from infrastructure.enhanced_file_manager import EnhancedFileManager
    from infrastructure.docker_manager import DockerManager
    
    # Initialize managers
    file_manager = EnhancedFileManager()
    docker_manager = DockerManager()
    
    # LLM generate function (placeholder - integrate with your LLM)
    async def llm_generate(prompt: str) -> str:
        # TODO: Integrate with Ollama or your LLM
        # For now, return a mock response
        return json.dumps({
            "files": [],
            "improvements": []
        })
    
    # Create endless mode agent
    agent = EndlessModeAgent(
        project_id=request.project_id,
        file_manager=file_manager,
        docker_manager=docker_manager,
        llm_generate_func=llm_generate,
        quality_threshold=request.quality_threshold
    )
    
    # Store session
    active_sessions[request.project_id] = agent
    
    # Start endless mode in background
    asyncio.create_task(agent.start_endless_mode(
        initial_task=request.task,
        status_callback=None  # Will use streaming endpoint
    ))
    
    return {
        "success": True,
        "message": "Endless Mode started",
        "project_id": request.project_id
    }

@router.get("/status/{project_id}")
async def get_endless_mode_status(project_id: str):
    """Get current status of endless mode for a project"""
    agent = active_sessions.get(project_id)
    
    if not agent:
        return {
            "active": False,
            "message": "No active endless mode session"
        }
    
    stats = agent.get_stats()
    
    return {
        "success": True,
        "status": {
            "active": stats["active"],
            "iteration": stats["iteration"],
            "improvements_made": stats["improvements_made"],
            "quality_score": stats["quality_scores"][-1] if stats["quality_scores"] else 0,
            "average_quality": stats["average_quality"],
            "improvement_history": stats["improvement_history"][-10:]  # Last 10
        }
    }

@router.post("/stop/{project_id}")
async def stop_endless_mode(project_id: str):
    """Stop endless mode for a project"""
    agent = active_sessions.get(project_id)
    
    if not agent:
        raise HTTPException(status_code=404, detail="No active endless mode session")
    
    agent.stop()
    del active_sessions[project_id]
    
    return {
        "success": True,
        "message": "Endless Mode stopped",
        "final_stats": agent.get_stats()
    }

@router.get("/stream/{project_id}")
async def stream_endless_mode(project_id: str):
    """
    Stream real-time updates from endless mode
    
    Returns Server-Sent Events (SSE) with:
    - Iteration updates
    - Quality scores
    - Improvements being made
    - File changes
    - Test results
    """
    agent = active_sessions.get(project_id)
    
    if not agent:
        raise HTTPException(status_code=404, detail="No active endless mode session")
    
    async def event_generator():
        """Generate SSE events"""
        last_iteration = 0
        
        while agent.active:
            # Get current stats
            stats = agent.get_stats()
            
            # Send update if iteration changed
            if stats["iteration"] != last_iteration:
                last_iteration = stats["iteration"]
                
                event_data = {
                    "type": "iteration_update",
                    "iteration": stats["iteration"],
                    "quality_score": stats["quality_scores"][-1] if stats["quality_scores"] else 0,
                    "improvements_count": stats["improvements_made"],
                    "average_quality": stats["average_quality"]
                }
                
                yield f"data: {json.dumps(event_data)}\n\n"
            
            # Wait before next check
            await asyncio.sleep(1)
        
        # Send final event
        yield f"data: {json.dumps({'type': 'stopped', 'message': 'Endless Mode stopped'})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

@router.get("/list")
async def list_active_sessions():
    """List all active endless mode sessions"""
    sessions = []
    
    for project_id, agent in active_sessions.items():
        stats = agent.get_stats()
        sessions.append({
            "project_id": project_id,
            "active": stats["active"],
            "iteration": stats["iteration"],
            "quality_score": stats["quality_scores"][-1] if stats["quality_scores"] else 0
        })
    
    return {
        "success": True,
        "sessions": sessions,
        "total": len(sessions)
    }
