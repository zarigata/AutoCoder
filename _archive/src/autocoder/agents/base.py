from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel
import structlog

from autocoder.llm.orchestrator import LLMOrchestrator, TaskComplexity
from autocoder.llm.base import Message

logger = structlog.get_logger()


class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    BLOCKED = "blocked"


class AgentResult(BaseModel):
    status: AgentStatus
    output: Any
    metadata: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    next_steps: Optional[List[str]] = None


class Agent(ABC):
    def __init__(
        self,
        name: str,
        description: str,
        llm_orchestrator: LLMOrchestrator,
        complexity: TaskComplexity = TaskComplexity.MEDIUM
    ):
        self.name = name
        self.description = description
        self.llm = llm_orchestrator
        self.complexity = complexity
        self.status = AgentStatus.IDLE
        self.logger = logger.bind(agent=name)

    @abstractmethod
    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> AgentResult:
        pass

    async def _generate_response(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> str:
        messages = [
            Message(role="system", content=system_prompt),
            Message(role="user", content=user_message)
        ]

        response = await self.llm.generate(
            messages=messages,
            complexity=self.complexity,
            temperature=temperature,
            max_tokens=max_tokens
        )

        return response.content

    async def _generate_stream(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ):
        messages = [
            Message(role="system", content=system_prompt),
            Message(role="user", content=user_message)
        ]

        async for chunk in self.llm.generate_stream(
            messages=messages,
            complexity=self.complexity,
            temperature=temperature,
            max_tokens=max_tokens
        ):
            yield chunk

    def get_system_prompt(self) -> str:
        return f"""You are {self.name}, an AI agent specialized in {self.description}.
Your role is to help with coding tasks by providing expert assistance in your domain.
Always be precise, thorough, and follow best practices."""

    async def validate_input(self, task: str, context: Optional[Dict[str, Any]] = None) -> bool:
        return bool(task and task.strip())

    def set_status(self, status: AgentStatus) -> None:
        self.status = status
        self.logger.info(f"Status changed to {status}")
