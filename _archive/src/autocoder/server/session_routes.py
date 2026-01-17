"""
API routes for multi-session orchestration and management.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


class MasterTaskRequest(BaseModel):
    """Request for master-coordinated task execution."""
    task: str
    context: Optional[Dict[str, Any]] = None
    max_workers: Optional[int] = 5
    strategy: Optional[str] = "auto"  # auto, parallel, sequential


class SessionCreateRequest(BaseModel):
    """Request to create a new session."""
    provider: Optional[str] = None
    model: Optional[str] = None


@router.post("/master-execute")
async def execute_with_master_coordination(request: MasterTaskRequest):
    """
    Execute a task using master LLM coordination.
    Master LLM breaks down the task and delegates to multiple worker sessions.
    """
    from autocoder.server.main import session_manager
    
    if not session_manager:
        raise HTTPException(status_code=503, detail="Session manager not initialized")
    
    try:
        result = await session_manager.execute_with_master_coordination(
            task=request.task,
            context=request.context
        )
        
        return {
            "status": "success",
            "data": result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/create")
async def create_session(request: SessionCreateRequest):
    """Create a new worker session."""
    from autocoder.server.main import session_manager
    
    if not session_manager:
        raise HTTPException(status_code=503, detail="Session manager not initialized")
    
    try:
        session_id = await session_manager.create_session(
            provider=request.provider,
            model=request.model
        )
        
        return {
            "status": "success",
            "session_id": session_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_sessions():
    """Get all active sessions."""
    from autocoder.server.main import session_manager
    
    if not session_manager:
        raise HTTPException(status_code=503, detail="Session manager not initialized")
    
    try:
        sessions = await session_manager.get_all_sessions()
        
        return {
            "status": "success",
            "sessions": sessions,
            "total": len(sessions)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}")
async def get_session_status(session_id: str):
    """Get status of a specific session."""
    from autocoder.server.main import session_manager
    
    if not session_manager:
        raise HTTPException(status_code=503, detail="Session manager not initialized")
    
    try:
        session = await session_manager.get_session_status(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {
            "status": "success",
            "session": session
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{session_id}")
async def cancel_session(session_id: str):
    """Cancel a running session."""
    from autocoder.server.main import session_manager
    
    if not session_manager:
        raise HTTPException(status_code=503, detail="Session manager not initialized")
    
    try:
        await session_manager.cancel_session(session_id)
        
        return {
            "status": "success",
            "message": f"Session {session_id} cancelled"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cleanup")
async def cleanup_sessions(keep_recent: int = 10):
    """Clean up old completed sessions."""
    from autocoder.server.main import session_manager
    
    if not session_manager:
        raise HTTPException(status_code=503, detail="Session manager not initialized")
    
    try:
        await session_manager.cleanup_completed_sessions(keep_recent=keep_recent)
        
        return {
            "status": "success",
            "message": f"Cleaned up old sessions, kept {keep_recent} most recent"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
