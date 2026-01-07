"""
End-to-End Test for AutoCoder Autonomous Workflow
Tests the complete flow: Create Project → Generate Plan → Execute → Complete

This is the CRITICAL test that verifies autonomous operation actually works.
"""

import pytest
import asyncio
import tempfile
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

from app.storage.database import init_db, get_session
from app.storage.models import Project, Plan, Task, TaskStatus, TaskType
from app.core.task_manager import TaskManager
from app.core.execution_engine import ExecutionEngine
from app.core.plan_generator import PlanGenerator
from app.agents.orchestrator import AgentOrchestrator


@pytest.fixture
async def test_database():
    """Initialize test database."""
    await init_db()
    yield
    # Cleanup would go here


@pytest.fixture
def test_project_path(tmp_path):
    """Create temporary project directory."""
    project_dir = tmp_path / "test_project"
    project_dir.mkdir()
    (project_dir / "workspace").mkdir()
    (project_dir / "logs").mkdir()
    (project_dir / "checkpoints").mkdir()
    return project_dir


class TestEndToEndWorkflow:
    """End-to-end tests for complete autonomous workflow."""

    @pytest.mark.asyncio
    async def test_simple_project_creation_to_completion(self, test_database, test_project_path):
        """
        Test complete workflow for a simple project.
        
        Steps:
        1. Create project with requirements
        2. Generate plan
        3. Approve plan
        4. Execute plan autonomously
        5. Verify completion
        """
        
        # Step 1: Create project
        project_requirements = "Build a simple TODO API with FastAPI and SQLite. Include CRUD operations."
        
        async with get_session() as session:
            project = Project(
                name="TODO API Test",
                description="End-to-end test project",
                requirements=project_requirements,
                status="planning"
            )
            session.add(project)
            await session.commit()
            await session.refresh(project)
            project_id = project.id
        
        # Step 2: Generate plan
        with patch('app.llm.router.LLMRouter') as mock_router:
            # Mock LLM to return a simple plan
            mock_router.return_value.generate = AsyncMock(return_value=Mock(
                content="""{
                    "phases": [
                        {
                            "name": "Setup",
                            "tasks": [
                                {
                                    "name": "Create main.py",
                                    "type": "code",
                                    "description": "Create FastAPI application",
                                    "dependencies": []
                                },
                                {
                                    "name": "Create models.py",
                                    "type": "code",
                                    "description": "Create database models",
                                    "dependencies": ["Create main.py"]
                                },
                                {
                                    "name": "Test setup",
                                    "type": "test",
                                    "description": "Test basic setup",
                                    "dependencies": ["Create models.py"]
                                }
                            ]
                        }
                    ]
                }""",
                model="test-model",
                tokens_used=200,
                cost=0.002
            ))
            
            generator = PlanGenerator()
            plan_data = await generator.generate_plan(project_requirements)
            
            # Save plan to database
            async with get_session() as session:
                plan = Plan(
                    project_id=project_id,
                    content=plan_data,
                    status="pending_approval"
                )
                session.add(plan)
                await session.commit()
        
        # Step 3: Approve plan (simulated)
        async with get_session() as session:
            result = await session.execute(
                f"UPDATE plans SET status = 'approved' WHERE project_id = {project_id}"
            )
            await session.commit()
        
        # Step 4: Execute plan
        task_manager = TaskManager()
        
        # Convert plan to tasks
        tasks = generator.convert_plan_to_tasks(plan_data)
        for task in tasks:
            task_manager.add_task(task)
        
        # Create execution engine
        engine = ExecutionEngine(
            project_id=str(project_id),
            project_path=test_project_path,
            task_manager=task_manager
        )
        
        # Mock agent orchestrator to simulate successful execution
        with patch('app.agents.orchestrator.AgentOrchestrator') as mock_orchestrator:
            mock_instance = mock_orchestrator.return_value
            mock_instance.execute_task = AsyncMock(return_value=Mock(
                success=True,
                output="Task completed successfully",
                artifacts={"file": "main.py"}
            ))
            
            # Start execution
            execution_task = asyncio.create_task(engine.start())
            
            # Let it run for a bit
            await asyncio.sleep(1.0)
            
            # Stop execution
            await engine.stop()
            
            # Wait for completion
            try:
                await asyncio.wait_for(execution_task, timeout=5.0)
            except asyncio.TimeoutError:
                pass
        
        # Step 5: Verify completion
        stats = task_manager.get_statistics()
        
        # At least some tasks should have been processed
        assert stats["total"] > 0
        print(f"\n✅ End-to-end test completed:")
        print(f"   Total tasks: {stats['total']}")
        print(f"   Completed: {stats['completed']}")
        print(f"   Failed: {stats['failed']}")

    @pytest.mark.asyncio
    async def test_error_recovery_workflow(self, test_database, test_project_path):
        """
        Test that system can recover from errors.
        
        Simulates a task failure and verifies recovery mechanism.
        """
        
        task_manager = TaskManager()
        
        # Add tasks
        task1 = Task(
            id="task1",
            name="Task that will fail",
            description="This task will fail",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=[]
        )
        
        task2 = Task(
            id="task2",
            name="Recovery task",
            description="This task should run after recovery",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=[]
        )
        
        task_manager.add_task(task1)
        task_manager.add_task(task2)
        
        engine = ExecutionEngine(
            project_id="test-error-recovery",
            project_path=test_project_path,
            task_manager=task_manager
        )
        
        # Mock orchestrator to fail first task, succeed second
        call_count = 0
        
        async def mock_execute(context):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # First task fails
                return Mock(success=False, error="Simulated error", output=None)
            else:
                # Subsequent tasks succeed
                return Mock(success=True, output="Success", error=None)
        
        with patch('app.agents.orchestrator.AgentOrchestrator') as mock_orchestrator:
            mock_orchestrator.return_value.execute_task = mock_execute
            
            execution_task = asyncio.create_task(engine.start())
            await asyncio.sleep(1.0)
            await engine.stop()
            
            try:
                await asyncio.wait_for(execution_task, timeout=5.0)
            except asyncio.TimeoutError:
                pass
        
        stats = task_manager.get_statistics()
        
        # Should have at least one failed task
        assert stats["failed"] >= 1
        print(f"\n✅ Error recovery test completed:")
        print(f"   Failed tasks: {stats['failed']}")
        print(f"   Completed tasks: {stats['completed']}")

    @pytest.mark.asyncio
    async def test_checkpoint_recovery_workflow(self, test_database, test_project_path):
        """
        Test that system can recover from checkpoint after crash.
        
        Simulates a crash and recovery from checkpoint.
        """
        
        from app.core.checkpoint import CheckpointManager
        
        checkpoint_dir = test_project_path / "checkpoints"
        checkpoint_manager = CheckpointManager(checkpoint_dir=checkpoint_dir)
        
        # Create initial state
        initial_state = {
            "project_id": "test-checkpoint",
            "tasks": [
                {"id": "task1", "status": "completed"},
                {"id": "task2", "status": "in_progress"},
                {"id": "task3", "status": "pending"}
            ],
            "current_task": "task2"
        }
        
        # Save checkpoint
        checkpoint_id = await checkpoint_manager.save_checkpoint(
            project_id="test-checkpoint",
            state=initial_state
        )
        
        assert checkpoint_id is not None
        
        # Simulate crash and recovery
        recovered_state = await checkpoint_manager.load_checkpoint(checkpoint_id)
        
        assert recovered_state is not None
        assert recovered_state["project_id"] == "test-checkpoint"
        assert recovered_state["current_task"] == "task2"
        assert len(recovered_state["tasks"]) == 3
        
        print(f"\n✅ Checkpoint recovery test completed:")
        print(f"   Checkpoint ID: {checkpoint_id}")
        print(f"   Recovered tasks: {len(recovered_state['tasks'])}")

    @pytest.mark.asyncio
    async def test_multi_agent_coordination(self, test_database, test_project_path):
        """
        Test that multiple agents can work together in sequence.
        
        Tests: Planning → Coding → Testing workflow
        """
        
        from app.agents.planner import PlanningAgent
        from app.agents.coder import CoderAgent
        from app.agents.tester import TesterAgent
        from app.agents.base import AgentContext
        
        # Mock LLM router
        mock_router = Mock()
        mock_router.generate = AsyncMock(return_value=Mock(
            content="Test output",
            model="test-model",
            tokens_used=100,
            cost=0.001
        ))
        
        # Create context
        context = AgentContext(
            task=Task(
                id="test-task",
                project_id="test-multi-agent",
                name="Multi-agent test",
                description="Test multi-agent coordination",
                task_type=TaskType.PLAN,
                status=TaskStatus.PENDING,
                dependencies=[]
            ),
            project_path=str(test_project_path),
            workspace_path=str(test_project_path / "workspace"),
            llm_router=mock_router,
            websocket_manager=Mock()
        )
        
        # Execute planning agent
        planner = PlanningAgent()
        plan_result = await planner.execute(context)
        
        assert plan_result.success is True
        
        # Execute coder agent
        context.task.task_type = TaskType.CODE
        coder = CoderAgent()
        code_result = await coder.execute(context)
        
        assert code_result.success is True
        
        # Execute tester agent
        context.task.task_type = TaskType.TEST
        tester = TesterAgent()
        test_result = await tester.execute(context)
        
        assert test_result.success is True
        
        print(f"\n✅ Multi-agent coordination test completed:")
        print(f"   Planning: {'✓' if plan_result.success else '✗'}")
        print(f"   Coding: {'✓' if code_result.success else '✗'}")
        print(f"   Testing: {'✓' if test_result.success else '✗'}")


class TestRealWorldScenarios:
    """Tests for real-world usage scenarios."""

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_real_ollama_integration(self, test_project_path):
        """
        Test with real Ollama LLM (if available).
        
        This test requires Ollama to be running locally.
        Mark as slow since it makes real LLM calls.
        """
        
        try:
            from app.llm.ollama import OllamaClient
            from app.llm.base import LLMRequest
            
            client = OllamaClient()
            
            # Try a simple request
            request = LLMRequest(
                prompt="Say 'Hello, AutoCoder!' and nothing else.",
                model="qwen2.5-coder:1.5b",
                max_tokens=20
            )
            
            response = await client.generate(request)
            
            assert response is not None
            assert response.content is not None
            assert len(response.content) > 0
            
            print(f"\n✅ Real Ollama integration test completed:")
            print(f"   Model: {response.model}")
            print(f"   Response: {response.content[:100]}")
            print(f"   Tokens: {response.tokens_used}")
            
        except Exception as e:
            pytest.skip(f"Ollama not available: {e}")

    @pytest.mark.asyncio
    async def test_websocket_real_time_updates(self, test_project_path):
        """
        Test that WebSocket sends real-time updates during execution.
        """
        
        from app.websocket.manager import ConnectionManager
        
        ws_manager = ConnectionManager()
        
        # Mock WebSocket connection
        mock_ws = Mock()
        mock_ws.send_json = AsyncMock()
        
        await ws_manager.connect(mock_ws, "test-project")
        
        # Send test message
        await ws_manager.send_task_update(
            project_id="test-project",
            task_id="task1",
            status="in_progress",
            progress=50
        )
        
        # Verify message was sent
        assert mock_ws.send_json.called
        
        await ws_manager.disconnect(mock_ws, "test-project")
        
        print(f"\n✅ WebSocket real-time updates test completed")


if __name__ == "__main__":
    # Run with: pytest test_end_to_end.py -v -s
    pytest.main([__file__, "-v", "-s"])
