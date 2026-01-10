"""
Base agent class and interfaces for specialized agents.
All agents inherit from BaseAgent and implement specific capabilities.
"""

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from app.llm.base import LLMProvider, LLMRequest, LLMResponse, TaskComplexity
from app.llm.router import router as llm_router
from app.storage.models import Task, TaskStatus, TaskType


class AgentType(str, Enum):
    """Types of specialized agents."""

    PLANNING = "planning"
    CODER = "coder"
    TESTER = "tester"
    DEBUGGER = "debugger"
    RESEARCH = "research"
    AFTERMATH = "aftermath"
    ORCHESTRATOR = "orchestrator"

    # New specialized agents
    ARCHITECTURE = "architecture"
    DEVOPS = "devops"
    SECURITY = "security"
    DOCUMENTATION = "documentation"
    PERFORMANCE = "performance"
    UIUX = "uiux"
    DATABASE = "database"


class AgentCapability(str, Enum):
    """Capabilities that agents can have."""

    CODE_GENERATION = "code_generation"
    CODE_ANALYSIS = "code_analysis"
    TEST_GENERATION = "test_generation"
    TEST_EXECUTION = "test_execution"
    ERROR_DIAGNOSIS = "error_diagnosis"
    ERROR_FIXING = "error_fixing"
    WEB_SEARCH = "web_search"
    DOCUMENTATION = "documentation"
    PLANNING = "planning"
    REVIEW = "review"

    # New capabilities for specialized agents
    ARCHITECTURE_DESIGN = "architecture_design"
    SYSTEM_DESIGN = "system_design"
    INFRASTRUCTURE = "infrastructure"
    DEPLOYMENT = "deployment"
    SECURITY_AUDIT = "security_audit"
    VULNERABILITY_SCAN = "vulnerability_scan"
    PERFORMANCE_ANALYSIS = "performance_analysis"
    OPTIMIZATION = "optimization"
    UI_DESIGN = "ui_design"
    UX_ANALYSIS = "ux_analysis"
    DATABASE_DESIGN = "database_design"
    SCHEMA_OPTIMIZATION = "schema_optimization"


@dataclass
class AgentContext:
    """
    Context provided to agents for task execution.
    Contains all information needed to execute a task.
    """

    task: Task
    project_id: str
    project_path: str
    workspace_path: str
    execution_id: str

    # Task-specific data
    task_data: Dict[str, Any]

    # Previous context from related tasks
    previous_results: List[Dict[str, Any]]

    # Additional metadata
    metadata: Dict[str, Any]


@dataclass
class AgentResult:
    """
    Result returned by an agent after task execution.
    Contains output, status, and any follow-up actions needed.
    """

    success: bool
    output: str
    error_message: Optional[str] = None

    # Files modified/created by this agent
    files_modified: List[str] = None
    files_created: List[str] = None

    # Follow-up tasks that should be created
    follow_up_tasks: List[Dict[str, Any]] = None

    # Artifacts (e.g., test results, error logs)
    artifacts: Dict[str, Any] = None

    # LLM usage information
    llm_response: Optional[LLMResponse] = None

    # Agent-specific metadata
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        """Initialize mutable defaults."""
        if self.files_modified is None:
            self.files_modified = []
        if self.files_created is None:
            self.files_created = []
        if self.follow_up_tasks is None:
            self.follow_up_tasks = []
        if self.artifacts is None:
            self.artifacts = {}
        if self.metadata is None:
            self.metadata = {}


class BaseAgent(ABC):
    """
    Base class for all specialized agents.
    Provides common functionality and defines interface.
    """

    def __init__(
        self,
        agent_type: AgentType,
        capabilities: List[AgentCapability],
        preferred_llm: Optional[LLMProvider] = None,
        default_complexity: TaskComplexity = TaskComplexity.MEDIUM,
    ):
        """
        Initialize base agent.

        Args:
            agent_type: Type of this agent
            capabilities: List of capabilities this agent has
            preferred_llm: Preferred LLM provider (None = use router's decision)
            default_complexity: Default task complexity for LLM routing
        """
        self.agent_type = agent_type
        self.capabilities = capabilities
        self.preferred_llm = preferred_llm
        self.default_complexity = default_complexity

    @abstractmethod
    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute a task with the given context.
        Must be implemented by each specialized agent.

        Args:
            context: Execution context with task and project information

        Returns:
            AgentResult with execution outcome
        """
        pass

    def can_handle(self, task: Task) -> bool:
        """
        Check if this agent can handle the given task.

        Args:
            task: Task to check

        Returns:
            True if agent can handle this task type
        """
        # Default implementation based on task type
        task_type_mapping = {
            TaskType.CODING: [AgentCapability.CODE_GENERATION],
            TaskType.TESTING: [
                AgentCapability.TEST_GENERATION,
                AgentCapability.TEST_EXECUTION,
            ],
            TaskType.DEBUGGING: [
                AgentCapability.ERROR_DIAGNOSIS,
                AgentCapability.ERROR_FIXING,
            ],
            TaskType.RESEARCH: [AgentCapability.WEB_SEARCH],
            TaskType.DOCUMENTATION: [AgentCapability.DOCUMENTATION],
        }

        required_capabilities = task_type_mapping.get(task.task_type, [])
        return any(cap in self.capabilities for cap in required_capabilities)

    async def generate_with_llm(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        complexity: Optional[TaskComplexity] = None,
        task_type: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> LLMResponse:
        """
        Generate text using the LLM router.

        Args:
            prompt: User prompt
            system_prompt: System prompt (instructions)
            complexity: Task complexity (None = use default)
            task_type: Task type for routing (e.g., "code_generation")
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            LLMResponse from the selected provider
        """
        request = LLMRequest(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
        )

        response = await llm_router.route(
            request=request,
            complexity=complexity or self.default_complexity,
            task_type=task_type,
            preferred_provider=self.preferred_llm,
        )

        if not response.success:
            raise Exception(f"LLM generation failed: {response.error_message}")

        return response

    def create_result(
        self,
        success: bool,
        output: str,
        error_message: Optional[str] = None,
        **kwargs,
    ) -> AgentResult:
        """
        Helper to create an AgentResult with common fields.

        Args:
            success: Whether execution succeeded
            output: Output text/content
            error_message: Error message if failed
            **kwargs: Additional AgentResult fields

        Returns:
            AgentResult instance
        """
        return AgentResult(
            success=success, output=output, error_message=error_message, **kwargs
        )

    async def validate_context(self, context: AgentContext) -> bool:
        """
        Validate that the context contains all required information.

        Args:
            context: Execution context to validate

        Returns:
            True if context is valid

        Raises:
            ValueError: If context is invalid
        """
        if not context.task:
            raise ValueError("Context must contain a task")

        if not context.project_id:
            raise ValueError("Context must contain a project_id")

        if not context.workspace_path:
            raise ValueError("Context must contain a workspace_path")

        return True

    def get_prompt_template(self, template_name: str) -> str:
        """
        Get a prompt template for this agent.
        Can be overridden by subclasses.

        Args:
            template_name: Name of the template

        Returns:
            Template string
        """
        # Default templates (can be overridden)
        templates = {
            "default": "You are a helpful coding assistant. Complete the following task:\n\n{task_description}",
        }

        return templates.get(template_name, templates["default"])


class AgentError(Exception):
    """Base exception for agent errors."""

    pass


class AgentExecutionError(AgentError):
    """Exception raised when agent execution fails."""

    pass


class AgentValidationError(AgentError):
    """Exception raised when agent validation fails."""

    pass
