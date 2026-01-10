"""
Agents module - Specialized agents for autonomous code development.

This module provides all specialized agents and the orchestrator
that coordinates them.

Available Agents (13 total):

Original 6 Agents:
- PlanningAgent: Creates detailed project plans
- CoderAgent: Generates code
- TesterAgent: Generates and runs tests
- DebuggerAgent: Analyzes and fixes errors
- ResearchAgent: Performs web research
- AftermathAgent: Post-completion review and iteration

New 7 Specialized Agents:
- ArchitectureAgent: System design and architectural decisions
- DevOpsAgent: Deployment, CI/CD, infrastructure
- SecurityAgent: Vulnerability scanning and secure coding
- DocumentationAgent: Comprehensive documentation generation
- PerformanceAgent: Code efficiency and optimization
- UIUXAgent: Frontend design and user experience
- DatabaseAgent: Schema optimization and database management

Orchestration:
- AgentOrchestrator: Routes tasks to appropriate agents
- AgentCoordinator: Coordinates complex multi-agent workflows
"""

from app.agents.aftermath import AftermathAgent
from app.agents.architecture import ArchitectureAgent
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
from app.agents.database import DatabaseAgent
from app.agents.debugger import DebuggerAgent
from app.agents.devops import DevOpsAgent
from app.agents.documentation import DocumentationAgent
from app.agents.orchestrator import (
    AgentCoordinator,
    AgentOrchestrator,
    get_orchestrator,
)
from app.agents.performance import PerformanceAgent
from app.agents.planner import PlanningAgent
from app.agents.researcher import ResearchAgent
from app.agents.security import SecurityAgent
from app.agents.tester import TesterAgent
from app.agents.uiux import UIUXAgent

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
    # Original 6 specialized agents
    "PlanningAgent",
    "CoderAgent",
    "TesterAgent",
    "DebuggerAgent",
    "ResearchAgent",
    "AftermathAgent",
    # New 7 specialized agents
    "ArchitectureAgent",
    "DevOpsAgent",
    "SecurityAgent",
    "DocumentationAgent",
    "PerformanceAgent",
    "UIUXAgent",
    "DatabaseAgent",
    # Orchestration
    "AgentOrchestrator",
    "AgentCoordinator",
    "get_orchestrator",
]
