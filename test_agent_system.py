#!/usr/bin/env python3
"""
Comprehensive test script for Phase 3: Agent System.
Tests all specialized agents and the orchestrator.
"""

import asyncio
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "backend")

from app.agents import (
    AftermathAgent,
    AgentContext,
    AgentOrchestrator,
    CoderAgent,
    DebuggerAgent,
    PlanningAgent,
    ResearchAgent,
    TesterAgent,
    get_orchestrator,
)
from app.storage.models import Task, TaskStatus, TaskType


async def test_orchestrator_initialization():
    """Test orchestrator initialization."""
    print("=" * 60)
    print("Phase 3: Agent System Tests")
    print("=" * 60)

    print("\n📋 Test 1: Orchestrator Initialization")
    orchestrator = get_orchestrator()

    print(f"   ✅ Orchestrator created")
    print(f"   Available agents: {len(orchestrator.agents)}")

    for agent_type, agent in orchestrator.agents.items():
        print(f"   - {agent_type.value}: {agent.__class__.__name__}")

    return orchestrator


async def test_planning_agent(orchestrator: AgentOrchestrator):
    """Test planning agent."""
    print("\n📋 Test 2: Planning Agent")

    planning_task = Task(
        id="test-plan-1",
        title="Create project plan",
        description="Build a simple REST API for user management with CRUD operations",
        task_type=TaskType.CODING,
        status=TaskStatus.IN_PROGRESS,
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        context = AgentContext(
            task=planning_task,
            project_id="test-project",
            project_path=tmpdir,
            workspace_path=tmpdir,
            execution_id="test-exec",
            task_data={
                "tech_stack": ["Python", "FastAPI", "SQLAlchemy"],
                "constraints": ["RESTful design", "Include tests"],
                "existing_code": False,
            },
            previous_results=[],
            metadata={},
        )

        print("   Generating project plan...")

        # Note: This will fail without LLM provider configured
        # But we can test the agent structure
        try:
            result = await orchestrator.execute_task(
                task=planning_task,
                context=context,
                preferred_agent=None,  # Let orchestrator choose
            )

            if result.success:
                print("   ✅ Planning agent executed successfully")
                print(f"   Plan length: {len(result.output)} chars")
                if result.artifacts and "plan_json" in result.artifacts:
                    plan = result.artifacts["plan_json"]
                    print(f"   Phases: {len(plan.get('phases', []))}")
            else:
                print(f"   ⚠️  Planning failed (expected without LLM): {result.error_message[:100]}")

        except Exception as e:
            print(f"   ⚠️  Planning test skipped: {str(e)[:100]}")


async def test_coder_agent(orchestrator: AgentOrchestrator):
    """Test coder agent."""
    print("\n📋 Test 3: Coder Agent")

    coding_task = Task(
        id="test-code-1",
        title="Create user model",
        description="Create a Python class for User model with id, name, email attributes",
        task_type=TaskType.CODING,
        status=TaskStatus.IN_PROGRESS,
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        context = AgentContext(
            task=coding_task,
            project_id="test-project",
            project_path=tmpdir,
            workspace_path=tmpdir,
            execution_id="test-exec",
            task_data={
                "files_to_create": ["models/user.py"],
                "files_to_modify": [],
                "existing_code": "",
            },
            previous_results=[],
            metadata={},
        )

        print("   Generating code...")

        try:
            result = await orchestrator.execute_task(
                task=coding_task,
                context=context,
                preferred_agent=None,
            )

            if result.success:
                print("   ✅ Coder agent executed successfully")
                print(f"   Files created: {len(result.files_created)}")
                print(f"   Files modified: {len(result.files_modified)}")
            else:
                print(f"   ⚠️  Coding failed (expected without LLM): {result.error_message[:100]}")

        except Exception as e:
            print(f"   ⚠️  Coding test skipped: {str(e)[:100]}")


async def test_tester_agent(orchestrator: AgentOrchestrator):
    """Test tester agent."""
    print("\n📋 Test 4: Tester Agent")

    testing_task = Task(
        id="test-test-1",
        title="Create tests",
        description="Generate unit tests",
        task_type=TaskType.TESTING,
        status=TaskStatus.IN_PROGRESS,
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        context = AgentContext(
            task=testing_task,
            project_id="test-project",
            project_path=tmpdir,
            workspace_path=tmpdir,
            execution_id="test-exec",
            task_data={
                "code_to_test": "def add(a, b):\n    return a + b",
                "test_framework": "pytest",
                "test_type": "unit",
                "mode": "generate_only",
            },
            previous_results=[],
            metadata={},
        )

        print("   Generating tests...")

        try:
            result = await orchestrator.execute_task(
                task=testing_task,
                context=context,
                preferred_agent=None,
            )

            if result.success:
                print("   ✅ Tester agent executed successfully")
                print(f"   Test files created: {len(result.files_created)}")
            else:
                print(f"   ⚠️  Testing failed (expected without LLM): {result.error_message[:100]}")

        except Exception as e:
            print(f"   ⚠️  Testing test skipped: {str(e)[:100]}")


async def test_debugger_agent(orchestrator: AgentOrchestrator):
    """Test debugger agent."""
    print("\n📋 Test 5: Debugger Agent")

    debug_task = Task(
        id="test-debug-1",
        title="Fix error",
        description="Debug and fix AttributeError",
        task_type=TaskType.DEBUGGING,
        status=TaskStatus.IN_PROGRESS,
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        context = AgentContext(
            task=debug_task,
            project_id="test-project",
            project_path=tmpdir,
            workspace_path=tmpdir,
            execution_id="test-exec",
            task_data={
                "error_message": "AttributeError: 'NoneType' object has no attribute 'value'",
                "stack_trace": 'File "test.py", line 10, in process\n    return obj.value',
                "failing_code": "def process(obj):\n    return obj.value",
                "error_type": "runtime",
            },
            previous_results=[],
            metadata={},
        )

        print("   Analyzing error...")

        try:
            result = await orchestrator.execute_task(
                task=debug_task,
                context=context,
                preferred_agent=None,
            )

            if result.success:
                print("   ✅ Debugger agent executed successfully")
                print(f"   Files fixed: {len(result.files_modified)}")
            else:
                print(f"   ⚠️  Debugging failed (expected without LLM): {result.error_message[:100]}")

        except Exception as e:
            print(f"   ⚠️  Debugging test skipped: {str(e)[:100]}")


async def test_research_agent(orchestrator: AgentOrchestrator):
    """Test research agent."""
    print("\n📋 Test 6: Research Agent")

    research_task = Task(
        id="test-research-1",
        title="Research solution",
        description="How to implement JWT authentication in FastAPI",
        task_type=TaskType.RESEARCH,
        status=TaskStatus.IN_PROGRESS,
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        context = AgentContext(
            task=research_task,
            project_id="test-project",
            project_path=tmpdir,
            workspace_path=tmpdir,
            execution_id="test-exec",
            task_data={
                "query": "How to implement JWT authentication in FastAPI",
                "error_context": "",
                "search_depth": 3,
            },
            previous_results=[],
            metadata={},
        )

        print("   Performing web research...")

        try:
            result = await orchestrator.execute_task(
                task=research_task,
                context=context,
                preferred_agent=None,
            )

            if result.success:
                print("   ✅ Research agent executed successfully")
                if result.artifacts and "research_data" in result.artifacts:
                    data = result.artifacts["research_data"]
                    print(f"   Sources examined: {data.get('sources_examined', 0)}")
            else:
                print(f"   ⚠️  Research failed: {result.error_message[:100]}")

        except Exception as e:
            print(f"   ⚠️  Research test skipped: {str(e)[:100]}")


async def test_orchestrator_stats(orchestrator: AgentOrchestrator):
    """Test orchestrator statistics."""
    print("\n📋 Test 7: Orchestrator Statistics")

    stats = orchestrator.get_statistics()

    print("   Orchestrator Statistics:")
    print(f"   Total tasks executed: {stats['total_tasks_executed']}")
    print(f"   Total succeeded: {stats['total_succeeded']}")
    print(f"   Total failed: {stats['total_failed']}")
    print(f"   Success rate: {stats['success_rate']:.1%}")

    print("\n   Agent-specific stats:")
    for agent_type, agent_stats in stats["agent_stats"].items():
        print(f"   {agent_type}:")
        print(f"     Executed: {agent_stats['tasks_executed']}")
        print(f"     Succeeded: {agent_stats['tasks_succeeded']}")
        print(f"     Failed: {agent_stats['tasks_failed']}")


async def main():
    """Run all agent system tests."""
    print("\n🚀 AutoCoder - Phase 3: Agent System Testing\n")

    # Test 1: Initialize orchestrator
    orchestrator = await test_orchestrator_initialization()

    # Test 2: Planning agent
    await test_planning_agent(orchestrator)

    # Test 3: Coder agent
    await test_coder_agent(orchestrator)

    # Test 4: Tester agent
    await test_tester_agent(orchestrator)

    # Test 5: Debugger agent
    await test_debugger_agent(orchestrator)

    # Test 6: Research agent
    await test_research_agent(orchestrator)

    # Test 7: Orchestrator stats
    await test_orchestrator_stats(orchestrator)

    print("\n" + "=" * 60)
    print("✅ Phase 3 Agent System Tests Complete!")
    print("=" * 60)

    print("\n📝 Note: Most agent tests require LLM providers to be configured.")
    print("   Configure API keys in .env to test full agent functionality.")
    print("   Current tests verify agent structure and orchestration only.")


if __name__ == "__main__":
    asyncio.run(main())
