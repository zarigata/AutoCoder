"""
Core module - Execution engine, task management, and planning.

This module contains the autonomous execution system (Ralph loop)
and related components for managing long-running code generation projects.
"""

from app.core.checkpoint import CheckpointManager
from app.core.execution_engine import ExecutionEngine, InterventionReason
from app.core.plan_generator import PlanGenerator
from app.core.plan_storage import PlanStorage
from app.core.task_manager import TaskDependencyError, TaskManager

__all__ = [
    "TaskManager",
    "TaskDependencyError",
    "ExecutionEngine",
    "InterventionReason",
    "CheckpointManager",
    "PlanGenerator",
    "PlanStorage",
]
