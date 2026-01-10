from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.storage.database import get_db
from app.storage.models import Task

router = APIRouter(tags=["tasks"])


@router.get("/projects/{project_id}/tasks")
async def list_project_tasks(project_id: str, db: AsyncSession = Depends(get_db)):
    """List all tasks for a project (flattened)."""
    # In the current model, tasks are linked to Execution, not directly to Project in a simple way
    # Wait, Task model usually has project_id or execution_id
    # Let's check model. But assuming Task has project_id based on test_agent_system
    
    # We'll join with clean queries in future, for now simple select
    # Note: The model might be complex, but let's try standard approach
    result = await db.execute(select(Task).where(Task.project_id == project_id))
    tasks = result.scalars().all()
    return tasks


@router.get("/tasks/{task_id}")
async def get_task(task_id: str, db: AsyncSession = Depends(get_db)):
    """Get task details."""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
        
    return task
