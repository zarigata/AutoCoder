import asyncio
from typing import List, Optional, Dict, Any, AsyncIterator
from enum import Enum
import structlog

from autocoder.llm.base import LLMProvider, Message, LLMResponse
from autocoder.llm.providers import OllamaProvider, ClaudeProvider, GeminiProvider, OpenAIProvider
from autocoder.core.config import settings

logger = structlog.get_logger()


class RoutingStrategy(str, Enum):
    COST_OPTIMIZED = "cost_optimized"
    QUALITY_FIRST = "quality_first"
    SPEED_FIRST = "speed_first"
    LOCAL_ONLY = "local_only"
    CLOUD_ONLY = "cloud_only"


class TaskComplexity(str, Enum):
    SIMPLE = "simple"
    MEDIUM = "medium"
    COMPLEX = "complex"


class LLMOrchestrator:
    def __init__(self):
        self.providers: Dict[str, LLMProvider] = {}
        self.routing_strategy = RoutingStrategy(settings.llm_routing_strategy)
        self._initialize_providers()

    def _initialize_providers(self) -> None:
        try:
            self.providers["ollama"] = OllamaProvider()
            logger.info("Ollama provider initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize Ollama: {e}")

        if settings.anthropic_api_key:
            try:
                self.providers["claude"] = ClaudeProvider()
                logger.info("Claude provider initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Claude: {e}")

        if settings.google_api_key:
            try:
                self.providers["gemini"] = GeminiProvider()
                logger.info("Gemini provider initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini: {e}")

        if settings.openai_api_key:
            try:
                self.providers["openai"] = OpenAIProvider()
                logger.info("OpenAI provider initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI: {e}")

        if not self.providers:
            raise RuntimeError("No LLM providers available. Please configure at least one provider.")

    async def generate(
        self,
        messages: List[Message],
        complexity: TaskComplexity = TaskComplexity.MEDIUM,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs: Any
    ) -> LLMResponse:
        if provider and provider in self.providers:
            selected_provider = self.providers[provider]
        else:
            selected_provider = await self._route_request(complexity)

        logger.info(
            "Generating response",
            provider=selected_provider.name,
            complexity=complexity,
            stream=stream
        )

        try:
            response = await selected_provider.generate(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream,
                **kwargs
            )
            
            logger.info(
                "Response generated",
                provider=response.provider,
                tokens=response.tokens_used,
                cost=response.cost,
                latency_ms=response.latency_ms
            )
            
            return response

        except Exception as e:
            logger.error(f"Error generating response: {e}", provider=selected_provider.name)
            
            if settings.llm_fallback_enabled and len(self.providers) > 1:
                logger.info("Attempting fallback to another provider")
                return await self._fallback_generate(messages, selected_provider.name, **kwargs)
            
            raise

    async def generate_stream(
        self,
        messages: List[Message],
        complexity: TaskComplexity = TaskComplexity.MEDIUM,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> AsyncIterator[str]:
        if provider and provider in self.providers:
            selected_provider = self.providers[provider]
        else:
            selected_provider = await self._route_request(complexity)

        logger.info(
            "Starting streaming response",
            provider=selected_provider.name,
            complexity=complexity
        )

        try:
            async for chunk in selected_provider.generate_stream(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            ):
                yield chunk

        except Exception as e:
            logger.error(f"Error in streaming: {e}", provider=selected_provider.name)
            raise

    async def _route_request(self, complexity: TaskComplexity) -> LLMProvider:
        if self.routing_strategy == RoutingStrategy.LOCAL_ONLY:
            if "ollama" in self.providers:
                return self.providers["ollama"]
            raise RuntimeError("Local-only routing requested but Ollama not available")

        if self.routing_strategy == RoutingStrategy.CLOUD_ONLY:
            cloud_providers = [p for name, p in self.providers.items() if name != "ollama"]
            if cloud_providers:
                return cloud_providers[0]
            raise RuntimeError("Cloud-only routing requested but no cloud providers available")

        if self.routing_strategy == RoutingStrategy.COST_OPTIMIZED:
            if settings.llm_local_first and "ollama" in self.providers:
                if complexity in [TaskComplexity.SIMPLE, TaskComplexity.MEDIUM]:
                    return self.providers["ollama"]
            
            if complexity == TaskComplexity.COMPLEX:
                if "claude" in self.providers:
                    return self.providers["claude"]
                elif "gemini" in self.providers:
                    return self.providers["gemini"]
            
            if "ollama" in self.providers:
                return self.providers["ollama"]

        if self.routing_strategy == RoutingStrategy.QUALITY_FIRST:
            if "claude" in self.providers:
                return self.providers["claude"]
            elif "openai" in self.providers:
                return self.providers["openai"]
            elif "gemini" in self.providers:
                return self.providers["gemini"]

        if self.routing_strategy == RoutingStrategy.SPEED_FIRST:
            if "ollama" in self.providers:
                return self.providers["ollama"]
            elif "gemini" in self.providers:
                return self.providers["gemini"]

        return list(self.providers.values())[0]

    async def _fallback_generate(
        self,
        messages: List[Message],
        failed_provider: str,
        **kwargs: Any
    ) -> LLMResponse:
        available_providers = [
            p for name, p in self.providers.items() 
            if name != failed_provider
        ]

        for provider in available_providers:
            try:
                logger.info(f"Trying fallback provider: {provider.name}")
                return await provider.generate(messages=messages, **kwargs)
            except Exception as e:
                logger.error(f"Fallback provider {provider.name} also failed: {e}")
                continue

        raise RuntimeError("All providers failed")

    async def health_check(self) -> Dict[str, bool]:
        results = {}
        
        tasks = {
            name: provider.health_check()
            for name, provider in self.providers.items()
        }
        
        completed = await asyncio.gather(*tasks.values(), return_exceptions=True)
        
        for (name, _), result in zip(tasks.items(), completed):
            results[name] = result if isinstance(result, bool) else False
        
        return results

    async def get_available_models(self) -> Dict[str, List[str]]:
        results = {}
        
        for name, provider in self.providers.items():
            try:
                models = await provider.get_available_models()
                results[name] = models
            except Exception as e:
                logger.error(f"Failed to get models from {name}: {e}")
                results[name] = []
        
        return results

    def estimate_cost(
        self,
        messages: List[Message],
        provider: str,
        model: Optional[str] = None
    ) -> float:
        if provider not in self.providers:
            return 0.0
        
        total_text = " ".join([msg.content for msg in messages])
        estimated_tokens = len(total_text.split()) * 1.3
        
        return self.providers[provider].calculate_cost(int(estimated_tokens), model or "")
