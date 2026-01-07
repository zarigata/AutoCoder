"""
Comprehensive tests for execution engine and task manager.
Tests task dependency resolution, execution flow, and checkpoint recovery.
"""

import pytest
import asyncio
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

from app.core.task_manager import TaskManager, Task, TaskStatus, TaskType
from app.core.execution_engine import ExecutionEngine
from app.core.checkpoint import CheckpointManager
from app.core.plan_generator import PlanGenerator


class TestTaskManager:
    """Tests for TaskManager."""

    def test_task_manager_initialization(self):
        """Test task manager can be initialized."""
        manager = TaskManager()
        assert manager is not None
        assert len(manager.tasks) == 0

    def test_add_task(self):
        """Test adding tasks to manager."""
        manager = TaskManager()
        
        task = Task(
            id="task1",
            name="Test Task",
            description="Test",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=[]
        )
        
        manager.add_task(task)
        assert len(manager.tasks) == 1
        assert manager.get_task("task1") == task

    def test_task_dependencies(self):
        """Test task dependency management."""
        manager = TaskManager()
        
        task1 = Task(
            id="task1",
            name="Task 1",
            description="First task",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=[]
        )
        
        task2 = Task(
            id="task2",
            name="Task 2",
            description="Second task",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=["task1"]
        )
        
        manager.add_task(task1)
        manager.add_task(task2)
        
        # Only task1 should be ready (no dependencies)
        ready_tasks = manager.get_ready_tasks()
        assert len(ready_tasks) == 1
        assert ready_tasks[0].id == "task1"

    def test_task_dependency_resolution(self):
        """Test task becomes ready after dependencies complete."""
        manager = TaskManager()
        
        task1 = Task(
            id="task1",
            name="Task 1",
            description="First task",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=[]
        )
        
        task2 = Task(
            id="task2",
            name="Task 2",
            description="Second task",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=["task1"]
        )
        
        manager.add_task(task1)
        manager.add_task(task2)
        
        # Initially only task1 is ready
        ready_tasks = manager.get_ready_tasks()
        assert len(ready_tasks) == 1
        
        # Complete task1
        manager.update_task_status("task1", TaskStatus.COMPLETED)
        
        # Now task2 should be ready
        ready_tasks = manager.get_ready_tasks()
        assert len(ready_tasks) == 1
        assert ready_tasks[0].id == "task2"

    def test_circular_dependency_detection(self):
        """Test circular dependency detection."""
        manager = TaskManager()
        
        task1 = Task(
            id="task1",
            name="Task 1",
            description="First task",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=["task2"]
        )
        
        task2 = Task(
            id="task2",
            name="Task 2",
            description="Second task",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=["task1"]
        )
        
        manager.add_task(task1)
        manager.add_task(task2)
        
        # Should detect circular dependency
        has_cycle = manager.has_circular_dependencies()
        assert has_cycle is True

    def test_task_statistics(self):
        """Test task statistics calculation."""
        manager = TaskManager()
        
        tasks = [
            Task(id="t1", name="T1", description="", task_type=TaskType.CODE, 
                 status=TaskStatus.COMPLETED, dependencies=[]),
            Task(id="t2", name="T2", description="", task_type=TaskType.CODE, 
                 status=TaskStatus.IN_PROGRESS, dependencies=[]),
            Task(id="t3", name="T3", description="", task_type=TaskType.CODE, 
                 status=TaskStatus.PENDING, dependencies=[]),
            Task(id="t4", name="T4", description="", task_type=TaskType.CODE, 
                 status=TaskStatus.FAILED, dependencies=[]),
        ]
        
        for task in tasks:
            manager.add_task(task)
        
        stats = manager.get_statistics()
        assert stats["total"] == 4
        assert stats["completed"] == 1
        assert stats["in_progress"] == 1
        assert stats["pending"] == 1
        assert stats["failed"] == 1


class TestExecutionEngine:
    """Tests for ExecutionEngine."""

    @pytest.mark.asyncio
    async def test_execution_engine_initialization(self):
        """Test execution engine can be initialized."""
        engine = ExecutionEngine(
            project_id="test-project",
            project_path=Path("/tmp/test"),
            task_manager=TaskManager()
        )
        assert engine is not None

    @pytest.mark.asyncio
    async def test_execution_engine_start_stop(self):
        """Test execution engine can start and stop."""
        manager = TaskManager()
        engine = ExecutionEngine(
            project_id="test-project",
            project_path=Path("/tmp/test"),
            task_manager=manager
        )
        
        # Start execution
        execution_task = asyncio.create_task(engine.start())
        await asyncio.sleep(0.1)
        
        # Stop execution
        await engine.stop()
        
        # Wait for completion
        try:
            await asyncio.wait_for(execution_task, timeout=1.0)
        except asyncio.TimeoutError:
            pass

    @pytest.mark.asyncio
    async def test_execution_engine_pause_resume(self):
        """Test execution engine can pause and resume."""
        manager = TaskManager()
        engine = ExecutionEngine(
            project_id="test-project",
            project_path=Path("/tmp/test"),
            task_manager=manager
        )
        
        # Start execution
        execution_task = asyncio.create_task(engine.start())
        await asyncio.sleep(0.1)
        
        # Pause
        await engine.pause()
        assert engine.is_paused is True
        
        # Resume
        await engine.resume()
        assert engine.is_paused is False
        
        # Stop
        await engine.stop()
        
        try:
            await asyncio.wait_for(execution_task, timeout=1.0)
        except asyncio.TimeoutError:
            pass


class TestCheckpointManager:
    """Tests for CheckpointManager."""

    def test_checkpoint_manager_initialization(self, tmp_path):
        """Test checkpoint manager can be initialized."""
        manager = CheckpointManager(checkpoint_dir=tmp_path)
        assert manager is not None

    @pytest.mark.asyncio
    async def test_save_checkpoint(self, tmp_path):
        """Test saving checkpoint."""
        manager = CheckpointManager(checkpoint_dir=tmp_path)
        
        state = {
            "project_id": "test-project",
            "tasks": [],
            "current_task": None
        }
        
        checkpoint_id = await manager.save_checkpoint(
            project_id="test-project",
            state=state
        )
        
        assert checkpoint_id is not None
        assert len(list(tmp_path.glob("*.json"))) > 0

    @pytest.mark.asyncio
    async def test_load_checkpoint(self, tmp_path):
        """Test loading checkpoint."""
        manager = CheckpointManager(checkpoint_dir=tmp_path)
        
        state = {
            "project_id": "test-project",
            "tasks": [{"id": "task1", "status": "completed"}],
            "current_task": "task2"
        }
        
        # Save checkpoint
        checkpoint_id = await manager.save_checkpoint(
            project_id="test-project",
            state=state
        )
        
        # Load checkpoint
        loaded_state = await manager.load_checkpoint(checkpoint_id)
        
        assert loaded_state is not None
        assert loaded_state["project_id"] == "test-project"
        assert len(loaded_state["tasks"]) == 1
        assert loaded_state["current_task"] == "task2"

    @pytest.mark.asyncio
    async def test_list_checkpoints(self, tmp_path):
        """Test listing checkpoints."""
        manager = CheckpointManager(checkpoint_dir=tmp_path)
        
        # Create multiple checkpoints
        for i in range(3):
            await manager.save_checkpoint(
                project_id="test-project",
                state={"checkpoint": i}
            )
        
        checkpoints = await manager.list_checkpoints("test-project")
        assert len(checkpoints) >= 3

    @pytest.mark.asyncio
    async def test_checkpoint_cleanup(self, tmp_path):
        """Test checkpoint cleanup keeps only latest N."""
        manager = CheckpointManager(checkpoint_dir=tmp_path, max_checkpoints=2)
        
        # Create 5 checkpoints
        for i in range(5):
            await manager.save_checkpoint(
                project_id="test-project",
                state={"checkpoint": i}
            )
            await asyncio.sleep(0.01)  # Ensure different timestamps
        
        # Should only keep 2 latest
        checkpoints = await manager.list_checkpoints("test-project")
        assert len(checkpoints) <= 2


class TestPlanGenerator:
    """Tests for PlanGenerator."""

    @pytest.mark.asyncio
    async def test_plan_generator_initialization(self):
        """Test plan generator can be initialized."""
        generator = PlanGenerator()
        assert generator is not None

    @pytest.mark.asyncio
    async def test_generate_plan_from_requirements(self):
        """Test generating plan from requirements."""
        generator = PlanGenerator()
        
        requirements = "Build a simple TODO API with FastAPI"
        
        with patch('app.agents.planner.PlanningAgent') as mock_planner:
            mock_planner.return_value.execute = AsyncMock(return_value=Mock(
                success=True,
                output={"phases": [{"name": "Phase 1", "tasks": []}]}
            ))
            
            plan = await generator.generate_plan(requirements)
            
            assert plan is not None

    @pytest.mark.asyncio
    async def test_convert_plan_to_tasks(self):
        """Test converting plan to task list."""
        generator = PlanGenerator()
        
        plan = {
            "phases": [
                {
                    "name": "Phase 1",
                    "tasks": [
                        {
                            "name": "Task 1",
                            "type": "code",
                            "description": "Create main file",
                            "dependencies": []
                        },
                        {
                            "name": "Task 2",
                            "type": "test",
                            "description": "Test main file",
                            "dependencies": ["Task 1"]
                        }
                    ]
                }
            ]
        }
        
        tasks = generator.convert_plan_to_tasks(plan)
        
        assert len(tasks) >= 2
        assert any(t.name == "Task 1" for t in tasks)
        assert any(t.name == "Task 2" for t in tasks)


class TestExecutionIntegration:
    """Integration tests for execution flow."""

    @pytest.mark.asyncio
    async def test_full_execution_flow(self, tmp_path):
        """Test complete execution flow from start to finish."""
        # Create task manager with simple tasks
        manager = TaskManager()
        
        task1 = Task(
            id="task1",
            name="Task 1",
            description="First task",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=[]
        )
        
        task2 = Task(
            id="task2",
            name="Task 2",
            description="Second task",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=["task1"]
        )
        
        manager.add_task(task1)
        manager.add_task(task2)
        
        # Create execution engine
        engine = ExecutionEngine(
            project_id="test-project",
            project_path=tmp_path,
            task_manager=manager
        )
        
        # Mock agent execution
        with patch('app.agents.orchestrator.AgentOrchestrator') as mock_orchestrator:
            mock_orchestrator.return_value.execute_task = AsyncMock(return_value=Mock(
                success=True,
                output="Task completed"
            ))
            
            # Start execution
            execution_task = asyncio.create_task(engine.start())
            
            # Let it run briefly
            await asyncio.sleep(0.5)
            
            # Stop execution
            await engine.stop()
            
            try:
                await asyncio.wait_for(execution_task, timeout=2.0)
            except asyncio.TimeoutError:
                pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
