"""
Base LLM interface and common types.
All LLM providers must implement this interface.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional


class LLMProvider(str, Enum):
    """Supported LLM providers."""

    CLAUDE = "claude"
    GEMINI = "gemini"
    OLLAMA = "ollama"


class TaskComplexity(str, Enum):
    """Task complexity levels for LLM routing."""

    LOW = "low"  # Simple tasks, can use smaller/local models
    MEDIUM = "medium"  # Standard tasks
    HIGH = "high"  # Complex tasks, need powerful models


@dataclass
class LLMResponse:
    """Standard response from any LLM."""

    content: str  # Generated text
    provider: LLMProvider
    model: str
    tokens_input: int
    tokens_output: int
    cost: float  # Cost in USD
    latency_ms: float  # Response time in milliseconds
    success: bool = True
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class LLMRequest:
    """Standard request to any LLM."""

    prompt: str
    system_prompt: Optional[str] = None
    max_tokens: int = 4096
    temperature: float = 0.7
    top_p: float = 0.9
    stop_sequences: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class BaseLLM(ABC):
    """
    Base class for all LLM providers.
    Defines the interface that Claude, Gemini, and Ollama clients must implement.
    """

    def __init__(self, model: str, api_key: Optional[str] = None):
        """
        Initialize LLM client.

        Args:
            model: Model identifier (e.g., "claude-sonnet-4-5", "gemini-pro", "deepseek-coder")
            api_key: API key for the provider (not needed for Ollama)
        """
        self.model = model
        self.api_key = api_key
        self._provider = self._get_provider()

    @abstractmethod
    def _get_provider(self) -> LLMProvider:
        """Return the provider type for this client."""
        pass

    @abstractmethod
    async def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate text from the LLM.

        Args:
            request: LLM request with prompt and parameters

        Returns:
            LLMResponse with generated content and metadata
        """
        pass

    @abstractmethod
    async def check_availability(self) -> bool:
        """
        Check if the LLM provider is available and responsive.

        Returns:
            True if provider is available, False otherwise
        """
        pass

    @abstractmethod
    def estimate_cost(self, tokens_input: int, tokens_output: int) -> float:
        """
        Estimate the cost for a request based on token counts.

        Args:
            tokens_input: Number of input tokens
            tokens_output: Number of output tokens

        Returns:
            Estimated cost in USD
        """
        pass

    def get_provider(self) -> LLMProvider:
        """Get the provider type."""
        return self._provider

    def get_model(self) -> str:
        """Get the model identifier."""
        return self.model


@dataclass
class LLMConfig:
    """Configuration for an LLM provider."""

    provider: LLMProvider
    model: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None  # For Ollama
    enabled: bool = True
    max_retries: int = 3
    timeout_seconds: int = 60
    cost_per_1k_input_tokens: float = 0.0
    cost_per_1k_output_tokens: float = 0.0


# Default pricing for LLM providers (as of January 2026)
# These are approximate and should be updated based on actual pricing

DEFAULT_PRICING = {
    # Claude pricing (Anthropic)
    "claude-opus-4": {"input": 0.015, "output": 0.075},  # per 1K tokens
    "claude-sonnet-4": {"input": 0.003, "output": 0.015},
    "claude-sonnet-4-5": {"input": 0.003, "output": 0.015},
    "claude-haiku-4": {"input": 0.0008, "output": 0.004},
    # Gemini pricing (Google)
    "gemini-2.0-flash": {"input": 0.0001, "output": 0.0004},
    "gemini-1.5-pro": {"input": 0.00125, "output": 0.005},
    "gemini-1.5-flash": {"input": 0.00019, "output": 0.00075},
    # Ollama (local - free)
    "ollama": {"input": 0.0, "output": 0.0},
}
