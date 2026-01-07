"""
Gemini API client implementation.
Supports Google's Gemini models.
"""

import time
from typing import Optional

import google.generativeai as genai

from app.llm.base import BaseLLM, DEFAULT_PRICING, LLMProvider, LLMRequest, LLMResponse


class GeminiClient(BaseLLM):
    """
    Client for Google's Gemini models.
    Supports: Gemini 2.0 Flash, Gemini 1.5 Pro, Gemini 1.5 Flash
    """

    # Model mapping
    MODEL_MAP = {
        "gemini-2.0-flash": "gemini-2.0-flash-exp",
        "gemini-1.5-pro": "gemini-1.5-pro",
        "gemini-1.5-flash": "gemini-1.5-flash",
    }

    def __init__(self, model: str = "gemini-2.0-flash", api_key: Optional[str] = None):
        """
        Initialize Gemini client.

        Args:
            model: Gemini model name (e.g., "gemini-2.0-flash")
            api_key: Google API key
        """
        super().__init__(model, api_key)

        if not self.api_key:
            raise ValueError("Google API key is required")

        # Configure the API
        genai.configure(api_key=self.api_key)

        # Map to actual API model ID
        self.api_model = self.MODEL_MAP.get(model, model)

        # Create the model instance
        self.model_instance = genai.GenerativeModel(self.api_model)

    def _get_provider(self) -> LLMProvider:
        """Return Gemini as the provider."""
        return LLMProvider.GEMINI

    async def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate text using Gemini.

        Args:
            request: LLM request with prompt and parameters

        Returns:
            LLMResponse with generated content
        """
        start_time = time.time()

        try:
            # Build generation config
            generation_config = genai.types.GenerationConfig(
                max_output_tokens=request.max_tokens,
                temperature=request.temperature,
                top_p=request.top_p,
                stop_sequences=request.stop_sequences,
            )

            # Combine system prompt and user prompt if system prompt exists
            full_prompt = request.prompt
            if request.system_prompt:
                full_prompt = f"{request.system_prompt}\n\n{request.prompt}"

            # Generate content
            response = self.model_instance.generate_content(
                full_prompt, generation_config=generation_config
            )

            # Extract content
            content = response.text

            # Estimate tokens (Gemini doesn't provide exact counts in free tier)
            # Using approximate: 1 token ≈ 4 characters
            tokens_input = len(full_prompt) // 4
            tokens_output = len(content) // 4

            # Calculate cost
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
                metadata={
                    "finish_reason": (
                        response.candidates[0].finish_reason.name
                        if response.candidates
                        else "UNKNOWN"
                    )
                },
            )

        except Exception as e:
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
        Check if Gemini API is available.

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
        Estimate cost for Gemini API request.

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
            # Default to Gemini 2.0 Flash pricing (cheapest)
            pricing = DEFAULT_PRICING["gemini-2.0-flash"]

        input_cost = (tokens_input / 1000) * pricing["input"]
        output_cost = (tokens_output / 1000) * pricing["output"]

        return input_cost + output_cost
