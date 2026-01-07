"""
Agents module - Specialized agents for autonomous code development.

This module provides all specialized agents and the orchestrator
that coordinates them.

Available Agents:
- PlanningAgent: Creates detailed project plans
- CoderAgent: Generates code
- TesterAgent: Generates and runs tests
- DebuggerAgent: Analyzes and fixes errors
- ResearchAgent: Performs web research
- AftermathAgent: Post-completion review and iteration

Orchestration:
- AgentOrchestrator: Routes tasks to appropriate agents
- AgentCoordinator: Coordinates complex multi-agent workflows
"""

from app.agents.aftermath import AftermathAgent
from app.agents.base import (
    AgentCapability,
    AgentContext,
    AgentError,
    AgentExecutionError,
    AgentResult,
    AgentType,
    AgentValidationError,
    BaseAgent,
)
from app.agents.coder import CoderAgent
from app.agents.debugger import DebuggerAgent
from app.agents.orchestrator import (
    AgentCoordinator,
    AgentOrchestrator,
    get_orchestrator,
)
from app.agents.planner import PlanningAgent
from app.agents.researcher import ResearchAgent
from app.agents.tester import TesterAgent

__all__ = [
    # Base classes and types
    "BaseAgent",
    "AgentType",
    "AgentCapability",
    "AgentContext",
    "AgentResult",
    "AgentError",
    "AgentExecutionError",
    "AgentValidationError",
    # Specialized agents
    "PlanningAgent",
    "CoderAgent",
    "TesterAgent",
    "DebuggerAgent",
    "ResearchAgent",
    "AftermathAgent",
    # Orchestration
    "AgentOrchestrator",
    "AgentCoordinator",
    "get_orchestrator",
]
