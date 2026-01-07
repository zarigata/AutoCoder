"""
Execution Engine - Autonomous execution loop (Ralph Wiggum-inspired).
Runs tasks autonomously for hours/days with minimal user intervention.
"""

import asyncio
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from app.agents import AgentContext, AgentResult, get_orchestrator
from app.core.task_manager import TaskManager
from app.storage.models import (
    Execution,
    ExecutionState,
    Project,
    Task,
    TaskStatus,
    TaskType,
)
from app.websocket.manager import get_websocket_manager


class InterventionReason(str, Enum):
    """Reasons for user intervention."""

    SECRETS_REQUIRED = "secrets_required"
    GIT_CONFIG_REQUIRED = "git_config_required"
    MANUAL_TEST_REQUIRED = "manual_test_required"
    DECISION_REQUIRED = "decision_required"
    ERROR_UNRECOVERABLE = "error_unrecoverable"


class ExecutionEngine:
    """
    Autonomous execution engine implementing Ralph Wiggum pattern.

    The Ralph loop runs continuously, only interrupting for:
    - Missing secrets/environment variables
    - Git configuration (first time)
    - Manual test intervention
    - Unrecoverable errors requiring decisions

    Otherwise, it runs autonomously using agents to complete tasks.
    """

    def __init__(
        self,
        project: Project,
        execution: Execution,
        workspace_path: str,
    ):
        """
        Initialize execution engine.

        Args:
            project: Project being executed
            execution: Execution record
            workspace_path: Path to project workspace
        """
        self.project = project
        self.execution = execution
        workspace_path = workspace_path

        self.task_manager = TaskManager()
        self.orchestrator = get_orchestrator()
        self.websocket_manager = get_websocket_manager()

        self.state = ExecutionState.PENDING
        self.should_stop = False
        self.should_pause = False

        # Intervention tracking
        self.pending_intervention: Optional[Dict] = None

    async def run(self):
        """
        Main execution loop - the Ralph loop.

        Runs autonomously until:
        - All tasks complete
        - User intervention required
        - Unrecoverable error
        - Manual stop/pause requested
        """
        print(f"🚀 Starting execution for project: {self.project.name}")

        try:
            # Initialize
            await self._initialize()

            # Main Ralph loop
            while not self.should_stop:
                # Check for pause
                if self.should_pause:
                    await self._handle_pause()
                    continue

                # Check for pending intervention
                if self.pending_intervention:
                    await self._wait_for_intervention()
                    continue

                # Get ready tasks
                ready_tasks = self.task_manager.get_ready_tasks()

                if not ready_tasks:
                    # No ready tasks - check if we're done or blocked
                    if await self._check_completion():
                        break
                    else:
                        # Blocked - wait a bit
                        await asyncio.sleep(1)
                        continue

                # Execute ready tasks (can run multiple in parallel)
                await self._execute_tasks(ready_tasks)

                # Small delay between iterations
                await asyncio.sleep(0.1)

            # Finalize execution
            await self._finalize()

        except Exception as e:
            print(f"❌ Execution error: {e}")
            await self._handle_error(e)

    async def _initialize(self):
        """Initialize execution."""
        self.state = ExecutionState.RUNNING
        self.execution.state = ExecutionState.RUNNING
        self.execution.started_at = datetime.utcnow()

        # Broadcast start
        await self.websocket_manager.broadcast_execution_state(
            project_id=self.project.id,
            execution_id=self.execution.id,
            state=ExecutionState.RUNNING.value,
        )

        print("✅ Execution initialized")

    async def _execute_tasks(self, tasks: List[Task]):
        """
        Execute ready tasks.

        Args:
            tasks: Tasks ready for execution
        """
        # For now, execute sequentially
        # Future: can parallelize independent tasks
        for task in tasks:
            if self.should_stop or self.should_pause:
                break

            await self._execute_single_task(task)

    async def _execute_single_task(self, task: Task):
        """
        Execute a single task using agent orchestrator.

        Args:
            task: Task to execute
        """
        print(f"🔄 Executing task: {task.title}")

        # Update status
        self.task_manager.update_task_status(task.id, TaskStatus.IN_PROGRESS)

        # Broadcast start
        await self.websocket_manager.broadcast_task_update(
            project_id=self.project.id,
            task_id=task.id,
            status=TaskStatus.IN_PROGRESS.value,
            progress=0.0,
        )

        # Check if task requires intervention
        if await self._requires_intervention(task):
            return

        try:
            # Build agent context
            context = AgentContext(
                task=task,
                project_id=self.project.id,
                project_path=self.workspace_path,
                workspace_path=self.workspace_path,
                execution_id=self.execution.id,
                task_data=task.data or {},
                previous_results=[],  # TODO: load from previous tasks
                metadata={},
            )

            # Execute with agent orchestrator
            result = await self.orchestrator.execute_task(task, context)

            if result.success:
                # Task completed successfully
                self.task_manager.update_task_status(task.id, TaskStatus.COMPLETED)
                task.result = result.output

                # Handle follow-up tasks
                if result.follow_up_tasks:
                    await self._add_follow_up_tasks(task, result.follow_up_tasks)

                # Broadcast completion
                await self.websocket_manager.broadcast_task_update(
                    project_id=self.project.id,
                    task_id=task.id,
                    status=TaskStatus.COMPLETED.value,
                    progress=1.0,
                )

                print(f"✅ Task completed: {task.title}")

            else:
                # Task failed
                await self._handle_task_failure(task, result)

        except Exception as e:
            print(f"❌ Task execution error: {e}")
            await self._handle_task_error(task, e)

    async def _requires_intervention(self, task: Task) -> bool:
        """
        Check if task requires user intervention.

        Args:
            task: Task to check

        Returns:
            True if intervention required
        """
        # Check task type
        if task.task_type == TaskType.REQUEST_SECRETS:
            await self._request_intervention(
                reason=InterventionReason.SECRETS_REQUIRED,
                message=f"Task '{task.title}' requires secrets/API keys",
                task_id=task.id,
            )
            return True

        if task.task_type == TaskType.GIT_CONFIG:
            await self._request_intervention(
                reason=InterventionReason.GIT_CONFIG_REQUIRED,
                message=f"Git configuration required for '{task.title}'",
                task_id=task.id,
            )
            return True

        if task.task_type == TaskType.MANUAL_INTERVENTION:
            await self._request_intervention(
                reason=InterventionReason.MANUAL_TEST_REQUIRED,
                message=f"Manual intervention required: {task.description}",
                task_id=task.id,
            )
            return True

        return False

    async def _request_intervention(
        self, reason: InterventionReason, message: str, task_id: str
    ):
        """
        Request user intervention.

        Args:
            reason: Reason for intervention
            message: Message to user
            task_id: Task ID
        """
        print(f"⚠️  User intervention required: {message}")

        self.pending_intervention = {
            "reason": reason.value,
            "message": message,
            "task_id": task_id,
            "timestamp": datetime.utcnow().isoformat(),
        }

        # Broadcast intervention request
        await self.websocket_manager.request_user_input(
            project_id=self.project.id,
            prompt_id=f"intervention-{task_id}",
            prompt_type=reason.value,
            prompt_message=message,
            fields=[],  # TODO: define fields based on reason
        )

        # Update task status
        self.task_manager.update_task_status(task_id, TaskStatus.BLOCKED)

    async def _wait_for_intervention(self):
        """Wait for user to provide intervention response."""
        # TODO: Implement actual waiting mechanism
        # For now, just sleep
        await asyncio.sleep(1)

    async def _handle_task_failure(self, task: Task, result: AgentResult):
        """
        Handle task failure.

        Args:
            task: Failed task
            result: Agent result with error
        """
        print(f"⚠️  Task failed: {task.title}")
        print(f"   Error: {result.error_message}")

        # Mark as failed
        self.task_manager.update_task_status(task.id, TaskStatus.FAILED)
        task.error_message = result.error_message

        # Broadcast failure
        await self.websocket_manager.broadcast_task_update(
            project_id=self.project.id,
            task_id=task.id,
            status=TaskStatus.FAILED.value,
            progress=0.0,
        )

        # TODO: Implement retry logic or request intervention

    async def _handle_task_error(self, task: Task, error: Exception):
        """
        Handle task execution error.

        Args:
            task: Task that errored
            error: Exception
        """
        print(f"❌ Task error: {task.title}")
        print(f"   Exception: {error}")

        # Mark as failed
        self.task_manager.update_task_status(task.id, TaskStatus.FAILED)
        task.error_message = str(error)

        # Broadcast failure
        await self.websocket_manager.broadcast_task_update(
            project_id=self.project.id,
            task_id=task.id,
            status=TaskStatus.FAILED.value,
            progress=0.0,
        )

    async def _add_follow_up_tasks(
        self, parent_task: Task, follow_up_specs: List[Dict]
    ):
        """
        Add follow-up tasks generated by agent.

        Args:
            parent_task: Task that generated follow-ups
            follow_up_specs: List of task specifications
        """
        for spec in follow_up_specs:
            # Create new task
            new_task = Task(
                id=f"{parent_task.id}-follow-{len(follow_up_specs)}",
                title=spec.get("title", "Follow-up task"),
                description=spec.get("description", ""),
                task_type=spec.get("task_type", TaskType.CODING),
                status=TaskStatus.PENDING,
                priority=spec.get("priority", "medium"),
            )

            # Add to task manager with parent as dependency
            self.task_manager.add_task(new_task, dependencies=[parent_task.id])

            print(f"   ➕ Added follow-up task: {new_task.title}")

    async def _check_completion(self) -> bool:
        """
        Check if execution is complete.

        Returns:
            True if all tasks are done
        """
        stats = self.task_manager.get_statistics()

        # All tasks complete
        if stats["completed"] == stats["total"]:
            return True

        # Check for blocked/failed states
        if stats["failed"] > 0:
            print(f"⚠️  {stats['failed']} task(s) failed")

        if stats["blocked"] > 0:
            print(f"⚠️  {stats['blocked']} task(s) blocked")

        return False

    async def _handle_pause(self):
        """Handle pause state."""
        if self.state != ExecutionState.PAUSED:
            self.state = ExecutionState.PAUSED
            self.execution.state = ExecutionState.PAUSED

            await self.websocket_manager.broadcast_execution_state(
                project_id=self.project.id,
                execution_id=self.execution.id,
                state=ExecutionState.PAUSED.value,
            )

            print("⏸️  Execution paused")

        # Wait for resume
        await asyncio.sleep(1)

    async def _finalize(self):
        """Finalize execution."""
        stats = self.task_manager.get_statistics()

        if stats["completed"] == stats["total"]:
            self.state = ExecutionState.COMPLETED
            self.execution.state = ExecutionState.COMPLETED
            print(f"✅ Execution completed! All {stats['total']} tasks done.")

        else:
            self.state = ExecutionState.FAILED
            self.execution.state = ExecutionState.FAILED
            print(
                f"❌ Execution incomplete. {stats['completed']}/{stats['total']} tasks completed"
            )

        self.execution.completed_at = datetime.utcnow()

        # Broadcast completion
        await self.websocket_manager.broadcast_execution_state(
            project_id=self.project.id,
            execution_id=self.execution.id,
            state=self.state.value,
        )

    async def _handle_error(self, error: Exception):
        """Handle execution error."""
        self.state = ExecutionState.FAILED
        self.execution.state = ExecutionState.FAILED
        self.execution.error_message = str(error)
        self.execution.completed_at = datetime.utcnow()

        await self.websocket_manager.broadcast_execution_state(
            project_id=self.project.id,
            execution_id=self.execution.id,
            state=ExecutionState.FAILED.value,
        )

    def pause(self):
        """Request pause."""
        self.should_pause = True
        print("⏸️  Pause requested")

    def resume(self):
        """Resume from pause."""
        self.should_pause = False
        print("▶️  Resuming...")

    def stop(self):
        """Request stop."""
        self.should_stop = True
        print("🛑 Stop requested")
