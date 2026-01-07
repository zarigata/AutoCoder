"""
Checkpoint System - Saves and restores execution state for recovery.
Enables resuming long-running executions after restarts.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from app.core.task_manager import TaskManager
from app.storage.models import Execution, ExecutionState, Project, Task, TaskStatus


class CheckpointManager:
    """
    Manages checkpoints for execution recovery.

    Checkpoints include:
    - Task states and results
    - Execution progress
    - Agent artifacts
    - Pending interventions
    """

    def __init__(self, project: Project, execution: Execution, checkpoint_dir: str):
        """
        Initialize checkpoint manager.

        Args:
            project: Project being executed
            execution: Execution record
            checkpoint_dir: Directory to store checkpoints
        """
        self.project = project
        self.execution = execution
        self.checkpoint_dir = Path(checkpoint_dir)

        # Create checkpoint directory
        os.makedirs(self.checkpoint_dir, exist_ok=True)

    async def save_checkpoint(
        self,
        task_manager: TaskManager,
        current_state: ExecutionState,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Save current execution state to checkpoint.

        Args:
            task_manager: Task manager with current tasks
            current_state: Current execution state
            metadata: Additional metadata to save

        Returns:
            Checkpoint ID
        """
        checkpoint_id = f"checkpoint_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        checkpoint_path = self.checkpoint_dir / f"{checkpoint_id}.json"

        # Build checkpoint data
        checkpoint_data = {
            "checkpoint_id": checkpoint_id,
            "timestamp": datetime.utcnow().isoformat(),
            "project_id": self.project.id,
            "execution_id": self.execution.id,
            "state": current_state.value,
            "tasks": self._serialize_tasks(task_manager),
            "dependencies": self._serialize_dependencies(task_manager),
            "statistics": task_manager.get_statistics(),
            "metadata": metadata or {},
        }

        # Write to file
        with open(checkpoint_path, "w", encoding="utf-8") as f:
            json.dump(checkpoint_data, f, indent=2)

        print(f"💾 Checkpoint saved: {checkpoint_id}")

        return checkpoint_id

    async def load_checkpoint(self, checkpoint_id: str) -> Dict[str, Any]:
        """
        Load checkpoint data.

        Args:
            checkpoint_id: Checkpoint ID to load

        Returns:
            Checkpoint data

        Raises:
            FileNotFoundError: If checkpoint not found
        """
        checkpoint_path = self.checkpoint_dir / f"{checkpoint_id}.json"

        if not checkpoint_path.exists():
            raise FileNotFoundError(f"Checkpoint {checkpoint_id} not found")

        with open(checkpoint_path, "r", encoding="utf-8") as f:
            checkpoint_data = json.load(f)

        print(f"📂 Checkpoint loaded: {checkpoint_id}")

        return checkpoint_data

    async def restore_from_checkpoint(
        self, checkpoint_id: str, task_manager: TaskManager
    ) -> ExecutionState:
        """
        Restore execution from checkpoint.

        Args:
            checkpoint_id: Checkpoint ID to restore from
            task_manager: Task manager to restore into

        Returns:
            Execution state from checkpoint
        """
        checkpoint_data = await self.load_checkpoint(checkpoint_id)

        # Restore tasks
        task_manager.clear()

        for task_data in checkpoint_data["tasks"]:
            task = self._deserialize_task(task_data)
            task_manager.add_task(task)

        # Restore dependencies
        for task_id, deps in checkpoint_data["dependencies"].items():
            for dep_id in deps:
                task_manager.add_dependency(task_id, dep_id)

        # Get state
        state = ExecutionState(checkpoint_data["state"])

        print(f"✅ Restored from checkpoint: {checkpoint_id}")
        print(f"   State: {state.value}")
        print(f"   Tasks: {checkpoint_data['statistics']['total']}")

        return state

    def get_latest_checkpoint(self) -> Optional[str]:
        """
        Get ID of most recent checkpoint.

        Returns:
            Latest checkpoint ID or None
        """
        checkpoints = sorted(self.checkpoint_dir.glob("checkpoint_*.json"))

        if not checkpoints:
            return None

        # Return filename without extension
        return checkpoints[-1].stem

    def list_checkpoints(self) -> list[Dict[str, Any]]:
        """
        List all available checkpoints.

        Returns:
            List of checkpoint info dictionaries
        """
        checkpoints = []

        for checkpoint_file in sorted(self.checkpoint_dir.glob("checkpoint_*.json")):
            try:
                with open(checkpoint_file, "r", encoding="utf-8") as f:
                    data = json.load(f)

                checkpoints.append(
                    {
                        "checkpoint_id": data["checkpoint_id"],
                        "timestamp": data["timestamp"],
                        "state": data["state"],
                        "tasks_total": data["statistics"]["total"],
                        "tasks_completed": data["statistics"]["completed"],
                    }
                )
            except Exception as e:
                print(f"⚠️  Error reading checkpoint {checkpoint_file}: {e}")
                continue

        return checkpoints

    def cleanup_old_checkpoints(self, keep_latest: int = 10):
        """
        Remove old checkpoints, keeping only the most recent ones.

        Args:
            keep_latest: Number of recent checkpoints to keep
        """
        checkpoints = sorted(self.checkpoint_dir.glob("checkpoint_*.json"))

        if len(checkpoints) <= keep_latest:
            return

        # Remove oldest checkpoints
        to_remove = checkpoints[:-keep_latest]

        for checkpoint_file in to_remove:
            try:
                checkpoint_file.unlink()
                print(f"🗑️  Removed old checkpoint: {checkpoint_file.stem}")
            except Exception as e:
                print(f"⚠️  Error removing checkpoint {checkpoint_file}: {e}")

    def _serialize_tasks(self, task_manager: TaskManager) -> list[Dict[str, Any]]:
        """Serialize tasks to JSON-compatible format."""
        serialized = []

        for task in task_manager.get_all_tasks():
            serialized.append(
                {
                    "id": task.id,
                    "title": task.title,
                    "description": task.description,
                    "task_type": task.task_type.value,
                    "status": task.status.value,
                    "priority": task.priority,
                    "result": task.result,
                    "error_message": task.error_message,
                    "data": task.data,
                    "started_at": task.started_at.isoformat()
                    if task.started_at
                    else None,
                    "completed_at": task.completed_at.isoformat()
                    if task.completed_at
                    else None,
                }
            )

        return serialized

    def _serialize_dependencies(
        self, task_manager: TaskManager
    ) -> Dict[str, list[str]]:
        """Serialize task dependencies."""
        return {
            task_id: list(deps)
            for task_id, deps in task_manager.dependencies.items()
        }

    def _deserialize_task(self, task_data: Dict[str, Any]) -> Task:
        """Deserialize task from JSON data."""
        task = Task(
            id=task_data["id"],
            title=task_data["title"],
            description=task_data["description"],
            task_type=task_data["task_type"],
            status=task_data["status"],
            priority=task_data.get("priority", "medium"),
        )

        task.result = task_data.get("result")
        task.error_message = task_data.get("error_message")
        task.data = task_data.get("data")

        if task_data.get("started_at"):
            task.started_at = datetime.fromisoformat(task_data["started_at"])

        if task_data.get("completed_at"):
            task.completed_at = datetime.fromisoformat(task_data["completed_at"])

        return task
