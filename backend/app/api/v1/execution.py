from typing import Dict, Optional
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.execution_engine import ExecutionEngine
from app.core.plan_storage import PlanStorage
from app.storage.database import get_db
from app.storage.models import Execution, ExecutionState, Project, ProjectState

router = APIRouter(tags=["execution"])

# In-memory registry of active execution engines
# Key: execution_id, Value: ExecutionEngine instance
active_engines: Dict[str, ExecutionEngine] = {}

plan_storage = PlanStorage()


@router.post("/projects/{project_id}/execute", status_code=status.HTTP_201_CREATED)
async def start_execution(
    project_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Start autonomous execution for a project."""
    # Get project
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    # Check if already executing
    if project.state == ProjectState.EXECUTING:
        # Check if we have an active engine
        # This is a simplification; in production we'd check DB for running execution
        pass

    # Create Execution record
    execution = Execution(
        id=str(uuid4()),
        project_id=project_id,
        state=ExecutionState.PENDING,
    )
    db.add(execution)
    
    # Update project state
    project.state = ProjectState.EXECUTING
    
    await db.commit()
    await db.refresh(execution)

    # Initialize Engine
    workspace_path = str(plan_storage.get_workspace_path(project_id))
    engine = ExecutionEngine(
        project=project,
        execution=execution,
        workspace_path=workspace_path,
    )

    # Register engine
    active_engines[execution.id] = engine

    # Start in background
    background_tasks.add_task(engine.run)

    return execution


@router.post("/executions/{execution_id}/pause")
async def pause_execution(execution_id: str):
    """Pause execution."""
    engine = active_engines.get(execution_id)
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Execution engine not found"
        )
    
    engine.pause()
    return {"status": "paused"}


@router.post("/executions/{execution_id}/resume")
async def resume_execution(execution_id: str):
    """Resume execution."""
    engine = active_engines.get(execution_id)
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Execution engine not found"
        )
    
    engine.resume()
    return {"status": "resumed"}


@router.post("/executions/{execution_id}/stop")
async def stop_execution(execution_id: str):
    """Stop execution."""
    engine = active_engines.get(execution_id)
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Execution engine not found"
        )
    
    engine.stop()
    
    # Clean up registry
    # We keep it briefly to allow final status update to complete
    # active_engines.pop(execution_id, None)
    
    return {"status": "stopped"}
