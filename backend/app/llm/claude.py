"""
Claude API client implementation.
Supports all Claude models via Anthropic API.
"""

import time
from typing import Optional

import anthropic

from app.llm.base import BaseLLM, DEFAULT_PRICING, LLMProvider, LLMRequest, LLMResponse


class ClaudeClient(BaseLLM):
    """
    Client for Anthropic's Claude models.
    Supports: Claude Opus 4, Sonnet 4, Sonnet 4.5, Haiku 4
    """

    # Model mapping for API calls
    MODEL_MAP = {
        "claude-opus-4": "claude-opus-4-20241120",
        "claude-opus-4-5": "claude-opus-4-5-20251101",
        "claude-sonnet-4": "claude-sonnet-4-20250514",
        "claude-sonnet-4-5": "claude-sonnet-4-5-20250929",
        "claude-haiku-4": "claude-haiku-4-20250514",
    }

    def __init__(self, model: str = "claude-sonnet-4-5", api_key: Optional[str] = None):
        """
        Initialize Claude client.

        Args:
            model: Claude model name (e.g., "claude-sonnet-4-5")
            api_key: Anthropic API key
        """
        super().__init__(model, api_key)

        if not self.api_key:
            raise ValueError("Claude API key is required")

        self.client = anthropic.Anthropic(api_key=self.api_key)

        # Map to actual API model ID
        self.api_model = self.MODEL_MAP.get(model, model)

    def _get_provider(self) -> LLMProvider:
        """Return Claude as the provider."""
        return LLMProvider.CLAUDE

    async def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate text using Claude.

        Args:
            request: LLM request with prompt and parameters

        Returns:
            LLMResponse with generated content
        """
        start_time = time.time()

        try:
            # Build messages
            messages = [{"role": "user", "content": request.prompt}]

            # Call Claude API
            response = self.client.messages.create(
                model=self.api_model,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                top_p=request.top_p,
                system=request.system_prompt if request.system_prompt else None,
                messages=messages,
                stop_sequences=request.stop_sequences,
            )

            # Extract content
            content = response.content[0].text

            # Calculate tokens and cost
            tokens_input = response.usage.input_tokens
            tokens_output = response.usage.output_tokens
            cost = self.estimate_cost(tokens_input, tokens_output)

            latency_ms = (time.time() - start_time) * 1000

            return LLMResponse(
                content=content,
                provider=self._provider,
                model=self.model,
                tokens_input=tokens_input,
                tokens_output=tokens_output,
                cost=cost,
                latency_ms=latency_ms,
                success=True,
                metadata={"stop_reason": response.stop_reason, "response_id": response.id},
            )

        except anthropic.APIError as e:
            latency_ms = (time.time() - start_time) * 1000
            return LLMResponse(
                content="",
                provider=self._provider,
                model=self.model,
                tokens_input=0,
                tokens_output=0,
                cost=0.0,
                latency_ms=latency_ms,
                success=False,
                error_message=str(e),
            )

    async def check_availability(self) -> bool:
        """
        Check if Claude API is available.

        Returns:
            True if available, False otherwise
        """
        try:
            # Simple test request
            test_request = LLMRequest(prompt="Hi", max_tokens=10)
            response = await self.generate(test_request)
            return response.success
        except Exception:
            return False

    def estimate_cost(self, tokens_input: int, tokens_output: int) -> float:
        """
        Estimate cost for Claude API request.

        Args:
            tokens_input: Number of input tokens
            tokens_output: Number of output tokens

        Returns:
            Estimated cost in USD
        """
        # Get pricing for this model
        pricing_key = self.model

        # Try to find pricing
        if pricing_key in DEFAULT_PRICING:
            pricing = DEFAULT_PRICING[pricing_key]
        else:
            # Default to Sonnet 4.5 pricing
            pricing = DEFAULT_PRICING["claude-sonnet-4-5"]

        input_cost = (tokens_input / 1000) * pricing["input"]
        output_cost = (tokens_output / 1000) * pricing["output"]

        return input_cost + output_cost
