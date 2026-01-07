"""
Ollama client implementation.
Supports local LLM models via Ollama.
"""

import time
from typing import Optional

import httpx

from app.llm.base import BaseLLM, LLMProvider, LLMRequest, LLMResponse


class OllamaClient(BaseLLM):
    """
    Client for Ollama local models.
    Supports: deepseek-coder, codellama, qwen2.5-coder, starcoder2, and any other Ollama models
    """

    def __init__(
        self, model: str = "deepseek-coder", base_url: str = "http://localhost:11434"
    ):
        """
        Initialize Ollama client.

        Args:
            model: Ollama model name (e.g., "deepseek-coder")
            base_url: Ollama API base URL (default: http://localhost:11434)
        """
        super().__init__(model, api_key=None)  # No API key needed for Ollama
        self.base_url = base_url.rstrip("/")

    def _get_provider(self) -> LLMProvider:
        """Return Ollama as the provider."""
        return LLMProvider.OLLAMA

    async def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate text using Ollama.

        Args:
            request: LLM request with prompt and parameters

        Returns:
            LLMResponse with generated content
        """
        start_time = time.time()

        try:
            # Build prompt with system message if provided
            full_prompt = request.prompt
            if request.system_prompt:
                full_prompt = f"{request.system_prompt}\n\n{request.prompt}"

            # Build request payload
            payload = {
                "model": self.model,
                "prompt": full_prompt,
                "stream": False,
                "options": {
                    "temperature": request.temperature,
                    "top_p": request.top_p,
                    "num_predict": request.max_tokens,
                },
            }

            # Add stop sequences if provided
            if request.stop_sequences:
                payload["options"]["stop"] = request.stop_sequences

            # Call Ollama API
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate", json=payload
                )
                response.raise_for_status()
                data = response.json()

            # Extract content
            content = data.get("response", "")

            # Get token counts from response
            tokens_input = data.get("prompt_eval_count", len(full_prompt) // 4)
            tokens_output = data.get("eval_count", len(content) // 4)

            # Ollama is free (local)
            cost = 0.0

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
                    "context_length": data.get("context", []),
                    "total_duration_ns": data.get("total_duration"),
                    "load_duration_ns": data.get("load_duration"),
                    "eval_duration_ns": data.get("eval_duration"),
                },
            )

        except httpx.HTTPError as e:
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
                error_message=f"Ollama HTTP error: {str(e)}",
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
                error_message=f"Ollama error: {str(e)}",
            )

    async def check_availability(self) -> bool:
        """
        Check if Ollama is available and the model is installed.

        Returns:
            True if available, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                # Check if Ollama is running
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()

                # Check if our model is installed
                data = response.json()
                models = [m["name"].split(":")[0] for m in data.get("models", [])]
                model_name = self.model.split(":")[0]  # Remove tag if present

                return model_name in models

        except Exception:
            return False

    def estimate_cost(self, tokens_input: int, tokens_output: int) -> float:
        """
        Estimate cost for Ollama request.

        Args:
            tokens_input: Number of input tokens
            tokens_output: Number of output tokens

        Returns:
            Cost in USD (always 0.0 for local Ollama)
        """
        return 0.0  # Ollama is free (local)

    async def list_available_models(self) -> list[str]:
        """
        List all models available in Ollama.

        Returns:
            List of model names
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                data = response.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []
