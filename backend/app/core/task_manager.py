"""
Task Manager - Manages task queue, dependencies, and execution order.
Coordinates task lifecycle and maintains execution state.
"""

import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Set
from uuid import uuid4

from app.storage.models import Task, TaskStatus, TaskType


class TaskDependencyError(Exception):
    """Raised when task dependencies cannot be resolved."""

    pass


class TaskManager:
    """
    Manages tasks, dependencies, and execution queue.

    Responsibilities:
    - Track task dependencies
    - Determine execution order
    - Manage task states
    - Detect circular dependencies
    - Queue tasks for execution
    """

    def __init__(self):
        """Initialize task manager."""
        self.tasks: Dict[str, Task] = {}
        self.dependencies: Dict[str, Set[str]] = {}  # task_id -> set of dependency task_ids
        self.dependents: Dict[str, Set[str]] = {}  # task_id -> set of dependent task_ids
        self.execution_queue: asyncio.Queue = asyncio.Queue()

    def add_task(self, task: Task, dependencies: Optional[List[str]] = None):
        """
        Add a task to the manager.

        Args:
            task: Task to add
            dependencies: List of task IDs this task depends on

        Raises:
            TaskDependencyError: If dependencies are invalid
        """
        if task.id in self.tasks:
            raise ValueError(f"Task {task.id} already exists")

        self.tasks[task.id] = task
        self.dependencies[task.id] = set()
        self.dependents[task.id] = set()

        if dependencies:
            for dep_id in dependencies:
                if dep_id not in self.tasks:
                    raise TaskDependencyError(
                        f"Dependency {dep_id} not found for task {task.id}"
                    )
                self.add_dependency(task.id, dep_id)

    def add_dependency(self, task_id: str, dependency_id: str):
        """
        Add a dependency between tasks.

        Args:
            task_id: ID of task that depends on dependency_id
            dependency_id: ID of task that task_id depends on

        Raises:
            TaskDependencyError: If circular dependency detected
        """
        if task_id not in self.tasks:
            raise TaskDependencyError(f"Task {task_id} not found")
        if dependency_id not in self.tasks:
            raise TaskDependencyError(f"Dependency {dependency_id} not found")

        # Check for circular dependency
        if self._would_create_cycle(task_id, dependency_id):
            raise TaskDependencyError(
                f"Adding dependency {dependency_id} to {task_id} would create a cycle"
            )

        self.dependencies[task_id].add(dependency_id)
        self.dependents[dependency_id].add(task_id)

    def _would_create_cycle(self, task_id: str, new_dependency: str) -> bool:
        """
        Check if adding a dependency would create a circular dependency.

        Args:
            task_id: Task to add dependency to
            new_dependency: Dependency to add

        Returns:
            True if cycle would be created
        """
        # If new_dependency depends on task_id (directly or indirectly),
        # then adding task_id -> new_dependency would create a cycle
        visited = set()
        to_visit = [new_dependency]

        while to_visit:
            current = to_visit.pop()
            if current == task_id:
                return True

            if current in visited:
                continue

            visited.add(current)
            to_visit.extend(self.dependencies.get(current, []))

        return False

    def get_ready_tasks(self) -> List[Task]:
        """
        Get tasks that are ready to execute (all dependencies completed).

        Returns:
            List of tasks ready for execution
        """
        ready = []

        for task_id, task in self.tasks.items():
            # Skip if not pending
            if task.status != TaskStatus.PENDING:
                continue

            # Check if all dependencies are completed
            deps = self.dependencies.get(task_id, set())
            if all(
                self.tasks[dep_id].status == TaskStatus.COMPLETED for dep_id in deps
            ):
                ready.append(task)

        return ready

    def get_blocked_tasks(self) -> List[Task]:
        """
        Get tasks that are blocked (waiting on dependencies).

        Returns:
            List of blocked tasks
        """
        blocked = []

        for task_id, task in self.tasks.items():
            if task.status != TaskStatus.PENDING:
                continue

            deps = self.dependencies.get(task_id, set())
            if deps and not all(
                self.tasks[dep_id].status == TaskStatus.COMPLETED for dep_id in deps
            ):
                blocked.append(task)

        return blocked

    def update_task_status(self, task_id: str, status: TaskStatus):
        """
        Update task status.

        Args:
            task_id: Task ID
            status: New status
        """
        if task_id not in self.tasks:
            raise ValueError(f"Task {task_id} not found")

        task = self.tasks[task_id]
        task.status = status

        if status == TaskStatus.IN_PROGRESS:
            task.started_at = datetime.utcnow()
        elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
            task.completed_at = datetime.utcnow()

    def get_task(self, task_id: str) -> Optional[Task]:
        """Get task by ID."""
        return self.tasks.get(task_id)

    def get_all_tasks(self) -> List[Task]:
        """Get all tasks."""
        return list(self.tasks.values())

    def get_task_dependencies(self, task_id: str) -> List[Task]:
        """
        Get all dependencies for a task.

        Args:
            task_id: Task ID

        Returns:
            List of dependency tasks
        """
        if task_id not in self.tasks:
            return []

        deps = self.dependencies.get(task_id, set())
        return [self.tasks[dep_id] for dep_id in deps if dep_id in self.tasks]

    def get_task_dependents(self, task_id: str) -> List[Task]:
        """
        Get all tasks that depend on this task.

        Args:
            task_id: Task ID

        Returns:
            List of dependent tasks
        """
        if task_id not in self.tasks:
            return []

        deps = self.dependents.get(task_id, set())
        return [self.tasks[dep_id] for dep_id in deps if dep_id in self.tasks]

    def get_execution_order(self) -> List[Task]:
        """
        Get tasks in execution order (topological sort).

        Returns:
            List of tasks in execution order

        Raises:
            TaskDependencyError: If circular dependency detected
        """
        # Kahn's algorithm for topological sort
        in_degree = {task_id: len(deps) for task_id, deps in self.dependencies.items()}
        queue = [task_id for task_id, degree in in_degree.items() if degree == 0]
        result = []

        while queue:
            task_id = queue.pop(0)
            result.append(self.tasks[task_id])

            # Reduce in-degree of dependents
            for dependent_id in self.dependents.get(task_id, set()):
                in_degree[dependent_id] -= 1
                if in_degree[dependent_id] == 0:
                    queue.append(dependent_id)

        # If we didn't process all tasks, there's a cycle
        if len(result) != len(self.tasks):
            raise TaskDependencyError("Circular dependency detected in task graph")

        return result

    def get_statistics(self) -> Dict[str, int]:
        """
        Get task statistics.

        Returns:
            Dictionary with task counts by status
        """
        stats = {
            "total": len(self.tasks),
            "pending": 0,
            "in_progress": 0,
            "completed": 0,
            "failed": 0,
            "cancelled": 0,
            "blocked": 0,
        }

        for task in self.tasks.values():
            if task.status == TaskStatus.PENDING:
                stats["pending"] += 1
            elif task.status == TaskStatus.IN_PROGRESS:
                stats["in_progress"] += 1
            elif task.status == TaskStatus.COMPLETED:
                stats["completed"] += 1
            elif task.status == TaskStatus.FAILED:
                stats["failed"] += 1
            elif task.status == TaskStatus.CANCELLED:
                stats["cancelled"] += 1
            elif task.status == TaskStatus.BLOCKED:
                stats["blocked"] += 1

        return stats

    def clear(self):
        """Clear all tasks and dependencies."""
        self.tasks.clear()
        self.dependencies.clear()
        self.dependents.clear()

    def __repr__(self) -> str:
        """String representation."""
        stats = self.get_statistics()
        return f"TaskManager(total={stats['total']}, pending={stats['pending']}, completed={stats['completed']})"
