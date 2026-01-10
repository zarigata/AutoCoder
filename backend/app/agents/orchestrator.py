"""
Agent Orchestrator - Routes tasks to specialized agents and manages execution.
Coordinates between all specialized agents including planning, coding, testing,
debugging, research, aftermath, architecture, devops, security, documentation,
performance, UI/UX, and database agents.
"""

import asyncio
from typing import Dict, List, Optional, Tuple

from app.agents.aftermath import AftermathAgent
from app.agents.architecture import ArchitectureAgent
from app.agents.base import AgentContext, AgentResult, AgentType, BaseAgent
from app.agents.coder import CoderAgent
from app.agents.database import DatabaseAgent
from app.agents.debugger import DebuggerAgent
from app.agents.devops import DevOpsAgent
from app.agents.documentation import DocumentationAgent
from app.agents.performance import PerformanceAgent
from app.agents.planner import PlanningAgent
from app.agents.researcher import ResearchAgent
from app.agents.security import SecurityAgent
from app.agents.tester import TesterAgent
from app.agents.uiux import UIUXAgent
from app.storage.models import Task, TaskStatus, TaskType


class AgentOrchestrator:
    """
    Orchestrator that manages all specialized agents.

    Responsibilities:
    - Route tasks to appropriate agents
    - Manage agent lifecycle
    - Handle parallel task execution
    - Coordinate inter-agent communication
    - Track agent performance
    """

    def __init__(self, cache_dir: Optional[str] = None):
        """
        Initialize orchestrator with all agents.

        Args:
            cache_dir: Cache directory for research agent
        """
        # Initialize all specialized agents (13 total: 6 original + 7 new)
        self.agents: Dict[AgentType, BaseAgent] = {
            # Original 6 agents
            AgentType.PLANNING: PlanningAgent(),
            AgentType.CODER: CoderAgent(),
            AgentType.TESTER: TesterAgent(),
            AgentType.DEBUGGER: DebuggerAgent(),
            AgentType.RESEARCH: ResearchAgent(cache_dir=cache_dir),
            AgentType.AFTERMATH: AftermathAgent(),
            # New 7 specialized agents
            AgentType.ARCHITECTURE: ArchitectureAgent(),
            AgentType.DEVOPS: DevOpsAgent(),
            AgentType.SECURITY: SecurityAgent(),
            AgentType.DOCUMENTATION: DocumentationAgent(),
            AgentType.PERFORMANCE: PerformanceAgent(),
            AgentType.UIUX: UIUXAgent(),
            AgentType.DATABASE: DatabaseAgent(),
        }

        # Track agent usage statistics
        self.agent_stats: Dict[AgentType, Dict[str, int]] = {
            agent_type: {"tasks_executed": 0, "tasks_succeeded": 0, "tasks_failed": 0}
            for agent_type in self.agents.keys()
        }

    async def execute_task(
        self,
        task: Task,
        context: AgentContext,
        preferred_agent: Optional[AgentType] = None,
    ) -> AgentResult:
        """
        Execute a task by routing it to the appropriate agent.

        Args:
            task: Task to execute
            context: Execution context
            preferred_agent: Optional preferred agent type

        Returns:
            AgentResult from the selected agent
        """
        # Select agent for this task
        agent_type = preferred_agent or self._select_agent_for_task(task)
        agent = self.agents.get(agent_type)

        if not agent:
            return AgentResult(
                success=False,
                output="",
                error_message=f"No agent available for type: {agent_type}",
            )

        # Update context with agent type
        context.metadata["selected_agent"] = agent_type.value

        # Execute task
        try:
            print(f"🤖 Executing task '{task.title}' with {agent_type.value} agent")

            result = await agent.execute(context)

            # Update statistics
            self.agent_stats[agent_type]["tasks_executed"] += 1
            if result.success:
                self.agent_stats[agent_type]["tasks_succeeded"] += 1
            else:
                self.agent_stats[agent_type]["tasks_failed"] += 1

            return result

        except Exception as e:
            self.agent_stats[agent_type]["tasks_executed"] += 1
            self.agent_stats[agent_type]["tasks_failed"] += 1

            return AgentResult(
                success=False,
                output="",
                error_message=f"Agent execution failed: {str(e)}",
            )

    async def execute_tasks_parallel(
        self, tasks: List[Tuple[Task, AgentContext]]
    ) -> List[AgentResult]:
        """
        Execute multiple independent tasks in parallel.

        Args:
            tasks: List of (task, context) tuples

        Returns:
            List of AgentResults in same order as tasks
        """
        # Create execution coroutines
        coroutines = [self.execute_task(task, context) for task, context in tasks]

        # Execute all in parallel
        results = await asyncio.gather(*coroutines, return_exceptions=True)

        # Handle exceptions
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                final_results.append(
                    AgentResult(
                        success=False,
                        output="",
                        error_message=f"Parallel execution failed: {str(result)}",
                    )
                )
            else:
                final_results.append(result)

        return final_results

    def _select_agent_for_task(self, task: Task) -> AgentType:
        """
        Select the most appropriate agent for a task.

        Args:
            task: Task to analyze

        Returns:
            AgentType to use
        """
        # Map task types to agent types
        task_type_mapping = {
            TaskType.CODING: AgentType.CODER,
            TaskType.TESTING: AgentType.TESTER,
            TaskType.DEBUGGING: AgentType.DEBUGGER,
            TaskType.RESEARCH: AgentType.RESEARCH,
            TaskType.DOCUMENTATION: AgentType.CODER,  # Coder can handle docs
            TaskType.REQUEST_SECRETS: None,  # Handled by execution engine, not agent
            TaskType.GIT_CONFIG: None,  # Handled by execution engine
            TaskType.MANUAL_INTERVENTION: None,  # Requires user interaction
        }

        agent_type = task_type_mapping.get(task.task_type)

        if agent_type is None:
            # Default to coder for unknown types
            agent_type = AgentType.CODER

        # Verify agent can handle this task
        agent = self.agents.get(agent_type)
        if agent and not agent.can_handle(task):
            # Fallback to finding any agent that can handle it
            for potential_agent_type, potential_agent in self.agents.items():
                if potential_agent.can_handle(task):
                    return potential_agent_type

            # Still default to original choice if no better option
            return agent_type

        return agent_type

    def get_agent(self, agent_type: AgentType) -> Optional[BaseAgent]:
        """
        Get a specific agent by type.

        Args:
            agent_type: Type of agent to retrieve

        Returns:
            Agent instance or None
        """
        return self.agents.get(agent_type)

    def get_statistics(self) -> Dict[str, any]:
        """
        Get orchestrator statistics.

        Returns:
            Dictionary with agent usage statistics
        """
        total_tasks = sum(stats["tasks_executed"] for stats in self.agent_stats.values())
        total_succeeded = sum(stats["tasks_succeeded"] for stats in self.agent_stats.values())
        total_failed = sum(stats["tasks_failed"] for stats in self.agent_stats.values())

        return {
            "total_tasks_executed": total_tasks,
            "total_succeeded": total_succeeded,
            "total_failed": total_failed,
            "success_rate": total_succeeded / total_tasks if total_tasks > 0 else 0.0,
            "agent_stats": {
                agent_type.value: stats for agent_type, stats in self.agent_stats.items()
            },
        }

    async def shutdown(self):
        """Graceful shutdown of all agents."""
        # Future: cleanup resources, save state, etc.
        print("🛑 Shutting down agent orchestrator...")

        # Log final statistics
        stats = self.get_statistics()
        print(f"   Total tasks executed: {stats['total_tasks_executed']}")
        print(f"   Success rate: {stats['success_rate']:.1%}")


class AgentCoordinator:
    """
    High-level coordinator for complex multi-agent workflows.
    Handles workflows that require multiple agents in sequence.
    """

    def __init__(self, orchestrator: AgentOrchestrator):
        """
        Initialize coordinator.

        Args:
            orchestrator: Agent orchestrator instance
        """
        self.orchestrator = orchestrator

    async def coordinate_code_and_test(
        self,
        coding_task: Task,
        coding_context: AgentContext,
    ) -> Tuple[AgentResult, Optional[AgentResult]]:
        """
        Coordinate coding followed by testing.

        Args:
            coding_task: Coding task
            coding_context: Coding context

        Returns:
            Tuple of (coding_result, testing_result)
        """
        # Step 1: Generate code
        coding_result = await self.orchestrator.execute_task(
            task=coding_task,
            context=coding_context,
            preferred_agent=AgentType.CODER,
        )

        if not coding_result.success:
            return coding_result, None

        # Step 2: Generate and run tests for the code
        # Create test task
        test_task = Task(
            id="auto-test",
            title=f"Test: {coding_task.title}",
            description=f"Generate tests for: {coding_task.description}",
            task_type=TaskType.TESTING,
            status=TaskStatus.IN_PROGRESS,
        )

        # Build test context with code from coding step
        test_context = AgentContext(
            task=test_task,
            project_id=coding_context.project_id,
            project_path=coding_context.project_path,
            workspace_path=coding_context.workspace_path,
            execution_id=coding_context.execution_id,
            task_data={
                "code_to_test": coding_result.output,
                "files_to_test": coding_result.files_created + coding_result.files_modified,
                "mode": "generate_and_run",
            },
            previous_results=[{"coding_result": coding_result.__dict__}],
            metadata={},
        )

        testing_result = await self.orchestrator.execute_task(
            task=test_task,
            context=test_context,
            preferred_agent=AgentType.TESTER,
        )

        return coding_result, testing_result

    async def coordinate_debug_and_fix(
        self,
        error_task: Task,
        error_context: AgentContext,
        max_retries: int = 3,
    ) -> AgentResult:
        """
        Coordinate debugging with optional research for unknown errors.

        Args:
            error_task: Task with error information
            error_context: Error context
            max_retries: Maximum debug attempts

        Returns:
            AgentResult from successful fix or final failure
        """
        for attempt in range(max_retries):
            print(f"🔧 Debug attempt {attempt + 1}/{max_retries}")

            # Attempt debug and fix
            debug_result = await self.orchestrator.execute_task(
                task=error_task,
                context=error_context,
                preferred_agent=AgentType.DEBUGGER,
            )

            if debug_result.success:
                # Check if research is needed
                if debug_result.artifacts.get("needs_research"):
                    print("🔍 Debugger suggests research for better solution")

                    # Trigger research
                    research_result = await self._research_error(error_context)

                    if research_result.success:
                        # Retry debug with research findings
                        error_context.task_data["research_findings"] = (
                            research_result.artifacts.get("research_data", {})
                        )
                        continue

                return debug_result

            # Failed - check if we should research
            if attempt < max_retries - 1:
                print("⚠️  Debug failed, attempting research...")
                research_result = await self._research_error(error_context)

                if research_result.success:
                    error_context.task_data["research_findings"] = (
                        research_result.artifacts.get("research_data", {})
                    )

        # All attempts failed
        return debug_result

    async def _research_error(self, error_context: AgentContext) -> AgentResult:
        """Research an error using research agent."""
        research_task = Task(
            id="auto-research",
            title="Research error solution",
            description="Research solution for error",
            task_type=TaskType.RESEARCH,
            status=TaskStatus.IN_PROGRESS,
        )

        research_context = AgentContext(
            task=research_task,
            project_id=error_context.project_id,
            project_path=error_context.project_path,
            workspace_path=error_context.workspace_path,
            execution_id=error_context.execution_id,
            task_data={
                "query": error_context.task_data.get("error_message", ""),
                "error_context": error_context.task_data.get("stack_trace", ""),
            },
            previous_results=[],
            metadata={},
        )

        return await self.orchestrator.execute_task(
            task=research_task,
            context=research_context,
            preferred_agent=AgentType.RESEARCH,
        )


# Global orchestrator instance
_orchestrator: Optional[AgentOrchestrator] = None


def get_orchestrator() -> AgentOrchestrator:
    """
    Get global orchestrator instance (singleton).

    Returns:
        AgentOrchestrator instance
    """
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator
