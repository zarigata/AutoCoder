"""
Comprehensive tests for all agent implementations.
Tests each agent's execute method, error handling, and integration.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.agents.planner import PlanningAgent
from app.agents.coder import CoderAgent
from app.agents.tester import TesterAgent
from app.agents.debugger import DebuggerAgent
from app.agents.researcher import ResearchAgent
from app.agents.aftermath import AftermathAgent
from app.agents.orchestrator import AgentOrchestrator
from app.storage.models import Task, TaskStatus, TaskType


@pytest.fixture
def mock_llm_router():
    """Mock LLM router for testing."""
    router = Mock()
    router.generate = AsyncMock(return_value=Mock(
        content="Test response",
        model="test-model",
        tokens_used=100,
        cost=0.001
    ))
    return router


@pytest.fixture
def sample_context():
    """Sample agent context for testing."""
    return AgentContext(
        task=Task(
            id="test-task-1",
            project_id="test-project",
            name="Test Task",
            description="Test task description",
            task_type=TaskType.CODE,
            status=TaskStatus.PENDING,
            dependencies=[]
        ),
        project_path="/tmp/test-project",
        workspace_path="/tmp/test-project/workspace",
        llm_router=Mock(),
        websocket_manager=Mock()
    )


class TestPlanningAgent:
    """Tests for Planning Agent."""

    @pytest.mark.asyncio
    async def test_planning_agent_initialization(self):
        """Test planning agent can be initialized."""
        agent = PlanningAgent()
        assert agent is not None
        assert agent.name == "Planning Agent"

    @pytest.mark.asyncio
    async def test_planning_agent_execute(self, sample_context, mock_llm_router):
        """Test planning agent can execute and generate a plan."""
        sample_context.llm_router = mock_llm_router
        
        # Mock LLM response with a simple plan
        mock_llm_router.generate.return_value = Mock(
            content='{"phases": [{"name": "Phase 1", "tasks": [{"name": "Task 1", "type": "code"}]}]}',
            model="test-model",
            tokens_used=100,
            cost=0.001
        )
        
        agent = PlanningAgent()
        result = await agent.execute(sample_context)
        
        assert result.success is True
        assert result.output is not None
        assert mock_llm_router.generate.called

    @pytest.mark.asyncio
    async def test_planning_agent_error_handling(self, sample_context, mock_llm_router):
        """Test planning agent handles errors gracefully."""
        sample_context.llm_router = mock_llm_router
        mock_llm_router.generate.side_effect = Exception("LLM error")
        
        agent = PlanningAgent()
        result = await agent.execute(sample_context)
        
        assert result.success is False
        assert result.error is not None


class TestCoderAgent:
    """Tests for Coder Agent."""

    @pytest.mark.asyncio
    async def test_coder_agent_initialization(self):
        """Test coder agent can be initialized."""
        agent = CoderAgent()
        assert agent is not None
        assert agent.name == "Coder Agent"

    @pytest.mark.asyncio
    async def test_coder_agent_execute(self, sample_context, mock_llm_router):
        """Test coder agent can execute and generate code."""
        sample_context.llm_router = mock_llm_router
        
        # Mock LLM response with code
        mock_llm_router.generate.return_value = Mock(
            content='def hello():\n    print("Hello, World!")',
            model="test-model",
            tokens_used=50,
            cost=0.0005
        )
        
        agent = CoderAgent()
        result = await agent.execute(sample_context)
        
        assert result.success is True
        assert mock_llm_router.generate.called


class TestTesterAgent:
    """Tests for Tester Agent."""

    @pytest.mark.asyncio
    async def test_tester_agent_initialization(self):
        """Test tester agent can be initialized."""
        agent = TesterAgent()
        assert agent is not None
        assert agent.name == "Tester Agent"

    @pytest.mark.asyncio
    async def test_tester_agent_execute(self, sample_context, mock_llm_router):
        """Test tester agent can execute and generate tests."""
        sample_context.llm_router = mock_llm_router
        sample_context.task.task_type = TaskType.TEST
        
        # Mock LLM response with test code
        mock_llm_router.generate.return_value = Mock(
            content='def test_hello():\n    assert hello() == "Hello, World!"',
            model="test-model",
            tokens_used=60,
            cost=0.0006
        )
        
        agent = TesterAgent()
        result = await agent.execute(sample_context)
        
        assert result.success is True
        assert mock_llm_router.generate.called


class TestDebuggerAgent:
    """Tests for Debugger Agent."""

    @pytest.mark.asyncio
    async def test_debugger_agent_initialization(self):
        """Test debugger agent can be initialized."""
        agent = DebuggerAgent()
        assert agent is not None
        assert agent.name == "Debugger Agent"

    @pytest.mark.asyncio
    async def test_debugger_agent_execute(self, sample_context, mock_llm_router):
        """Test debugger agent can analyze errors."""
        sample_context.llm_router = mock_llm_router
        sample_context.task.task_type = TaskType.DEBUG
        sample_context.task.metadata = {"error": "NameError: name 'x' is not defined"}
        
        # Mock LLM response with fix
        mock_llm_router.generate.return_value = Mock(
            content='The error is caused by undefined variable. Fix: x = 0',
            model="test-model",
            tokens_used=80,
            cost=0.0008
        )
        
        agent = DebuggerAgent()
        result = await agent.execute(sample_context)
        
        assert result.success is True
        assert mock_llm_router.generate.called


class TestResearchAgent:
    """Tests for Research Agent."""

    @pytest.mark.asyncio
    async def test_research_agent_initialization(self):
        """Test research agent can be initialized."""
        agent = ResearchAgent()
        assert agent is not None
        assert agent.name == "Research Agent"

    @pytest.mark.asyncio
    async def test_research_agent_execute(self, sample_context, mock_llm_router):
        """Test research agent can search for solutions."""
        sample_context.llm_router = mock_llm_router
        sample_context.task.task_type = TaskType.RESEARCH
        
        # Mock LLM response with research findings
        mock_llm_router.generate.return_value = Mock(
            content='Found solution: Use asyncio.gather() for concurrent execution',
            model="test-model",
            tokens_used=70,
            cost=0.0007
        )
        
        agent = ResearchAgent()
        result = await agent.execute(sample_context)
        
        assert result.success is True
        assert mock_llm_router.generate.called


class TestAftermathAgent:
    """Tests for Aftermath Agent."""

    @pytest.mark.asyncio
    async def test_aftermath_agent_initialization(self):
        """Test aftermath agent can be initialized."""
        agent = AftermathAgent()
        assert agent is not None
        assert agent.name == "Aftermath Agent"

    @pytest.mark.asyncio
    async def test_aftermath_agent_execute(self, sample_context, mock_llm_router):
        """Test aftermath agent can review project."""
        sample_context.llm_router = mock_llm_router
        sample_context.task.task_type = TaskType.REVIEW
        
        # Mock LLM response with review
        mock_llm_router.generate.return_value = Mock(
            content='Project completed successfully. All requirements met.',
            model="test-model",
            tokens_used=90,
            cost=0.0009
        )
        
        agent = AftermathAgent()
        result = await agent.execute(sample_context)
        
        assert result.success is True
        assert mock_llm_router.generate.called


class TestAgentOrchestrator:
    """Tests for Agent Orchestrator."""

    @pytest.mark.asyncio
    async def test_orchestrator_initialization(self):
        """Test orchestrator can be initialized."""
        orchestrator = AgentOrchestrator()
        assert orchestrator is not None

    @pytest.mark.asyncio
    async def test_orchestrator_routes_to_correct_agent(self, sample_context):
        """Test orchestrator routes tasks to correct agents."""
        orchestrator = AgentOrchestrator()
        
        # Test routing for different task types
        task_types = [
            (TaskType.PLAN, PlanningAgent),
            (TaskType.CODE, CoderAgent),
            (TaskType.TEST, TesterAgent),
            (TaskType.DEBUG, DebuggerAgent),
            (TaskType.RESEARCH, ResearchAgent),
            (TaskType.REVIEW, AftermathAgent),
        ]
        
        for task_type, expected_agent_class in task_types:
            sample_context.task.task_type = task_type
            agent = orchestrator.get_agent_for_task(sample_context.task)
            assert isinstance(agent, expected_agent_class)

    @pytest.mark.asyncio
    async def test_orchestrator_execute_task(self, sample_context, mock_llm_router):
        """Test orchestrator can execute a task."""
        sample_context.llm_router = mock_llm_router
        
        orchestrator = AgentOrchestrator()
        result = await orchestrator.execute_task(sample_context)
        
        assert result is not None
        assert isinstance(result, AgentResult)


class TestAgentErrorHandling:
    """Tests for agent error handling."""

    @pytest.mark.asyncio
    async def test_agent_handles_llm_timeout(self, sample_context, mock_llm_router):
        """Test agents handle LLM timeout gracefully."""
        mock_llm_router.generate.side_effect = asyncio.TimeoutError("LLM timeout")
        sample_context.llm_router = mock_llm_router
        
        agent = CoderAgent()
        result = await agent.execute(sample_context)
        
        assert result.success is False
        assert "timeout" in result.error.lower()

    @pytest.mark.asyncio
    async def test_agent_handles_invalid_response(self, sample_context, mock_llm_router):
        """Test agents handle invalid LLM responses."""
        mock_llm_router.generate.return_value = Mock(
            content="",  # Empty response
            model="test-model",
            tokens_used=0,
            cost=0
        )
        sample_context.llm_router = mock_llm_router
        
        agent = CoderAgent()
        result = await agent.execute(sample_context)
        
        # Agent should handle empty response
        assert result is not None


class TestAgentIntegration:
    """Integration tests for agent workflows."""

    @pytest.mark.asyncio
    async def test_plan_to_code_workflow(self, sample_context, mock_llm_router):
        """Test planning agent output can be used by coder agent."""
        sample_context.llm_router = mock_llm_router
        
        # Planning agent creates plan
        planner = PlanningAgent()
        plan_result = await planner.execute(sample_context)
        
        # Coder agent uses plan
        sample_context.task.task_type = TaskType.CODE
        sample_context.task.metadata = {"plan": plan_result.output}
        
        coder = CoderAgent()
        code_result = await coder.execute(sample_context)
        
        assert plan_result.success is True
        assert code_result.success is True

    @pytest.mark.asyncio
    async def test_code_to_test_workflow(self, sample_context, mock_llm_router):
        """Test coder agent output can be tested by tester agent."""
        sample_context.llm_router = mock_llm_router
        
        # Coder agent creates code
        coder = CoderAgent()
        code_result = await coder.execute(sample_context)
        
        # Tester agent creates tests
        sample_context.task.task_type = TaskType.TEST
        sample_context.task.metadata = {"code": code_result.output}
        
        tester = TesterAgent()
        test_result = await tester.execute(sample_context)
        
        assert code_result.success is True
        assert test_result.success is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
