"""
LLM Router for intelligent model selection based on task complexity and cost optimization.
Implements fallback mechanisms and cost controls.
"""

import asyncio
from typing import Dict, List, Optional

from app.config import settings
from app.llm.base import BaseLLM, LLMProvider, LLMRequest, LLMResponse, TaskComplexity
from app.llm.claude import ClaudeClient
from app.llm.ollama import OllamaClient

# Try to import Gemini, but handle Python 3.14 compatibility issues
GEMINI_AVAILABLE = False
GeminiClient = None
try:
    print("DEBUG: Attempting to import GeminiClient...")
    from app.llm.gemini import GeminiClient
    GEMINI_AVAILABLE = True
    print("DEBUG: GeminiClient imported successfully")
except BaseException as e:
    print(f"Warning: Gemini client not available (Python 3.14 compatibility issue): {e}")
    GEMINI_AVAILABLE = False
    GeminiClient = None


class LLMRouter:
    """
    Intelligent router for selecting the optimal LLM based on:
    - Task complexity
    - Cost optimization
    - Provider availability
    - Fallback chains
    """

    # Routing rules: Maps complexity to preferred providers in order
    ROUTING_RULES = {
        TaskComplexity.LOW: [
            LLMProvider.OLLAMA,  # Try local first (free)
            LLMProvider.GEMINI,  # Then cheap cloud
            LLMProvider.CLAUDE,  # Fallback to Claude
        ],
        TaskComplexity.MEDIUM: [
            LLMProvider.OLLAMA,  # Try local deepseek-coder first
            LLMProvider.GEMINI,  # Then Gemini (good balance)
            LLMProvider.CLAUDE,  # Fallback to Claude
        ],
        TaskComplexity.HIGH: [
            LLMProvider.CLAUDE,  # Claude first for complex tasks
            LLMProvider.GEMINI,  # Gemini as fallback
            LLMProvider.OLLAMA,  # Last resort (may not be suitable)
        ],
    }

    # Task-specific routing (overrides complexity-based routing)
    TASK_TYPE_ROUTING = {
        "code_generation": [LLMProvider.OLLAMA, LLMProvider.CLAUDE, LLMProvider.GEMINI],
        "planning": [LLMProvider.CLAUDE, LLMProvider.GEMINI, LLMProvider.OLLAMA],
        "testing": [LLMProvider.OLLAMA, LLMProvider.GEMINI, LLMProvider.CLAUDE],
        "debugging": [LLMProvider.CLAUDE, LLMProvider.GEMINI, LLMProvider.OLLAMA],
        "documentation": [LLMProvider.OLLAMA, LLMProvider.GEMINI, LLMProvider.CLAUDE],
    }

    def __init__(self):
        """Initialize the LLM router with all available providers."""
        self.providers: Dict[LLMProvider, BaseLLM] = {}
        self.provider_availability: Dict[LLMProvider, bool] = {}
        self._initialize_providers()

    def _initialize_providers(self):
        """Initialize all LLM providers based on configuration."""
        # Initialize Claude if API key is available
        if settings.anthropic_api_key:
            try:
                self.providers[LLMProvider.CLAUDE] = ClaudeClient(
                    model="claude-sonnet-4-5", api_key=settings.anthropic_api_key
                )
            except Exception as e:
                print(f"Warning: Could not initialize Claude: {e}")

        # Initialize Gemini if API key is available and client is supported
        if settings.google_api_key and GEMINI_AVAILABLE:
            try:
                self.providers[LLMProvider.GEMINI] = GeminiClient(
                    model="gemini-2.0-flash", api_key=settings.google_api_key
                )
            except Exception as e:
                print(f"Warning: Could not initialize Gemini: {e}")
        elif settings.google_api_key and not GEMINI_AVAILABLE:
            print("Warning: Gemini API key set but client not available (Python 3.14 compatibility)")

        # Initialize Ollama (always try, it's local)
        try:
            self.providers[LLMProvider.OLLAMA] = OllamaClient(
                model=settings.ollama_default_model, base_url=settings.ollama_base_url
            )
        except Exception as e:
            print(f"Warning: Could not initialize Ollama: {e}")

    async def check_all_providers(self):
        """Check availability of all providers."""
        tasks = []
        for provider, client in self.providers.items():
            tasks.append(self._check_provider(provider, client))

        await asyncio.gather(*tasks)

    async def _check_provider(self, provider: LLMProvider, client: BaseLLM):
        """Check if a single provider is available."""
        try:
            available = await client.check_availability()
            self.provider_availability[provider] = available
        except Exception:
            self.provider_availability[provider] = False

    def get_available_providers(self) -> List[LLMProvider]:
        """Get list of currently available providers."""
        return [
            provider
            for provider, available in self.provider_availability.items()
            if available
        ]

    async def route(
        self,
        request: LLMRequest,
        complexity: TaskComplexity = TaskComplexity.MEDIUM,
        task_type: Optional[str] = None,
        preferred_provider: Optional[LLMProvider] = None,
    ) -> LLMResponse:
        """
        Route an LLM request to the optimal provider.

        Args:
            request: The LLM request to process
            complexity: Task complexity level
            task_type: Optional task type for specialized routing
            preferred_provider: Optional preferred provider (still uses fallback on failure)

        Returns:
            LLMResponse from the selected provider
        """
        # Determine routing order
        if preferred_provider and preferred_provider in self.providers:
            # Use preferred provider first, then fall back to normal routing
            routing_order = [preferred_provider] + [
                p for p in self._get_routing_order(complexity, task_type) if p != preferred_provider
            ]
        else:
            routing_order = self._get_routing_order(complexity, task_type)

        # Filter to only available providers
        routing_order = [p for p in routing_order if p in self.providers]

        if not routing_order:
            return LLMResponse(
                content="",
                provider=LLMProvider.OLLAMA,
                model="none",
                tokens_input=0,
                tokens_output=0,
                cost=0.0,
                latency_ms=0.0,
                success=False,
                error_message="No LLM providers available",
            )

        # Try each provider in order
        last_error = None
        for provider in routing_order:
            client = self.providers[provider]

            try:
                print(f"🤖 Trying {provider.value} for request...")
                response = await client.generate(request)

                if response.success:
                    print(f"✅ {provider.value} succeeded")
                    return response
                else:
                    last_error = response.error_message
                    print(f"⚠️  {provider.value} failed: {last_error}")

            except Exception as e:
                last_error = str(e)
                print(f"❌ {provider.value} error: {last_error}")
                continue

        # All providers failed
        return LLMResponse(
            content="",
            provider=routing_order[0] if routing_order else LLMProvider.OLLAMA,
            model="none",
            tokens_input=0,
            tokens_output=0,
            cost=0.0,
            latency_ms=0.0,
            success=False,
            error_message=f"All providers failed. Last error: {last_error}",
        )

    def _get_routing_order(
        self, complexity: TaskComplexity, task_type: Optional[str] = None
    ) -> List[LLMProvider]:
        """
        Get routing order based on complexity and task type.

        Args:
            complexity: Task complexity
            task_type: Optional task type

        Returns:
            Ordered list of providers to try
        """
        # Task-specific routing takes precedence
        if task_type and task_type in self.TASK_TYPE_ROUTING:
            routing_order = self.TASK_TYPE_ROUTING[task_type].copy()
        else:
            # Use complexity-based routing
            routing_order = self.ROUTING_RULES[complexity].copy()

        # If prefer_local_models is enabled, prioritize Ollama
        if settings.prefer_local_models and LLMProvider.OLLAMA in routing_order:
            routing_order.remove(LLMProvider.OLLAMA)
            routing_order.insert(0, LLMProvider.OLLAMA)

        return routing_order

    def get_provider_stats(self) -> Dict[str, any]:
        """Get statistics about available providers."""
        return {
            "total_providers": len(self.providers),
            "available_providers": len(self.get_available_providers()),
            "providers": {
                provider.value: {
                    "available": self.provider_availability.get(provider, False),
                    "model": client.get_model(),
                }
                for provider, client in self.providers.items()
            },
        }


# Global router instance
router = LLMRouter()
