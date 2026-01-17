import time
from typing import AsyncIterator, Dict, List, Optional, Any
import httpx
from autocoder.llm.base import LLMProvider, Message, LLMResponse
from autocoder.core.config import settings
import logging

logger = logging.getLogger(__name__)

class OllamaProvider(LLMProvider):
    """
    Ollama provider for local LLM execution.
    Supports all Ollama-compatible models with enhanced detection.
    """
    
    def __init__(self, base_url: str = "http://localhost:11434", timeout: int = 300):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.alternative_endpoints = [
            "http://localhost:11434",
            "http://127.0.0.1:11434",
            "http://0.0.0.0:11434",
        ]
        self.connected_endpoint = None
        super().__init__("ollama", {
            "base_url": self.base_url,
            "default_model": settings.ollama_default_model,
            "timeout": self.timeout
        })
        self.client = httpx.AsyncClient(base_url=self.config["base_url"], timeout=self.config["timeout"])

    async def generate(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs: Any
    ) -> LLMResponse:
        start_time = time.time()
        model = model or self.config["default_model"]
        
        formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
        
        payload = {
            "model": model,
            "messages": formatted_messages,
            "stream": False,
            "options": {
                "temperature": temperature,
            }
        }
        
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens

        if stream:
            async with self.client.stream("POST", "/api/chat", json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        import json
                        data = json.loads(line)
                        if "message" in data and "content" in data["message"]:
                            yield data["message"]["content"]
        else:
            response = await self.client.post("/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()
            
            latency_ms = (time.time() - start_time) * 1000
            
            return LLMResponse(
                content=data["message"]["content"],
                model=model,
                provider=self.name,
                tokens_used=data.get("eval_count", 0) + data.get("prompt_eval_count", 0),
                cost=0.0,
                latency_ms=latency_ms,
                metadata={"done": data.get("done", False)}
            )

    async def generate_stream(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> AsyncIterator[str]:
        model = model or self.config["default_model"]
        formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
        
        payload = {
            "model": model,
            "messages": formatted_messages,
            "stream": True,
            "options": {"temperature": temperature}
        }
        
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens

        async with self.client.stream("POST", "/api/chat", json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line:
                    import json
                    data = json.loads(line)
                    if "message" in data and "content" in data["message"]:
                        yield data["message"]["content"]

    async def count_tokens(self, text: str, model: Optional[str] = None) -> int:
        return len(text.split()) * 1.3

    async def get_available_models(self) -> List[str]:
        response = await self.client.get("/api/tags")
        response.raise_for_status()
        data = response.json()
        return [model["name"] for model in data.get("models", [])]

    async def health_check(self) -> bool:
        """Check if Ollama is running and accessible with multiple endpoint attempts."""
        # Try configured endpoint first
        if await self._check_endpoint(self.base_url):
            self.connected_endpoint = self.base_url
            logger.info(f"Ollama connected at {self.base_url}")
            return True
        
        # Try alternative endpoints
        for endpoint in self.alternative_endpoints:
            if endpoint != self.base_url:
                if await self._check_endpoint(endpoint):
                    self.connected_endpoint = endpoint
                    logger.info(f"Ollama connected at alternative endpoint {endpoint}")
                    return True
        
        # Check if Ollama process is running but not responding
        if await self._is_ollama_process_running():
            logger.warning("Ollama process detected but not responding on any endpoint")
        else:
            logger.error("Ollama process not detected. Run 'ollama serve' to start it.")
        
        return False
    
    async def _check_endpoint(self, endpoint: str) -> bool:
        """Check if a specific endpoint is accessible."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{endpoint}/api/tags")
                return response.status_code == 200
        except Exception:
            return False
    
    async def _is_ollama_process_running(self) -> bool:
        """Check if Ollama process is running on the system."""
        try:
            import subprocess
            import asyncio
            
            # Check for ollama process
            result = await asyncio.to_thread(
                subprocess.run,
                ["pgrep", "-f", "ollama"],
                capture_output=True,
                timeout=2
            )
            
            return result.returncode == 0
            
        except Exception:
            return False


class ClaudeProvider(LLMProvider):
    def __init__(self):
        super().__init__("claude", {
            "api_key": settings.anthropic_api_key,
            "default_model": settings.claude_model,
            "max_tokens": settings.claude_max_tokens
        })
        
        if not self.config["api_key"]:
            raise ValueError("Anthropic API key not configured")
        
        from anthropic import AsyncAnthropic
        self.client = AsyncAnthropic(api_key=self.config["api_key"])

    async def generate(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs: Any
    ) -> LLMResponse:
        start_time = time.time()
        model = model or self.config["default_model"]
        max_tokens = max_tokens or self.config["max_tokens"]
        
        formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
        
        response = await self.client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=formatted_messages
        )
        
        latency_ms = (time.time() - start_time) * 1000
        tokens_used = response.usage.input_tokens + response.usage.output_tokens
        
        return LLMResponse(
            content=response.content[0].text,
            model=model,
            provider=self.name,
            tokens_used=tokens_used,
            cost=self.calculate_cost(tokens_used, model),
            latency_ms=latency_ms,
            metadata={"stop_reason": response.stop_reason}
        )

    async def generate_stream(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> AsyncIterator[str]:
        model = model or self.config["default_model"]
        max_tokens = max_tokens or self.config["max_tokens"]
        
        formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
        
        async with self.client.messages.stream(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=formatted_messages
        ) as stream:
            async for text in stream.text_stream:
                yield text

    async def count_tokens(self, text: str, model: Optional[str] = None) -> int:
        return await self.client.count_tokens(text)

    async def get_available_models(self) -> List[str]:
        return ["claude-3-5-sonnet-20240620", "claude-3-opus-20240229", "claude-3-sonnet-20240229"]

    async def health_check(self) -> bool:
        try:
            await self.client.messages.create(
                model=self.config["default_model"],
                max_tokens=10,
                messages=[{"role": "user", "content": "test"}]
            )
            return True
        except Exception:
            return False

    def calculate_cost(self, tokens: int, model: str) -> float:
        pricing = {
            "claude-3-5-sonnet-20240620": {"input": 0.003, "output": 0.015},
            "claude-3-opus-20240229": {"input": 0.015, "output": 0.075},
            "claude-3-sonnet-20240229": {"input": 0.003, "output": 0.015}
        }
        
        if model in pricing:
            return (tokens / 1000) * (pricing[model]["input"] + pricing[model]["output"]) / 2
        return 0.0


class GeminiProvider(LLMProvider):
    def __init__(self):
        super().__init__("gemini", {
            "api_key": settings.google_api_key,
            "default_model": settings.gemini_model,
            "max_tokens": settings.gemini_max_tokens
        })
        
        if not self.config["api_key"]:
            raise ValueError("Google API key not configured")
        
        import google.generativeai as genai
        genai.configure(api_key=self.config["api_key"])
        self.genai = genai

    async def generate(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs: Any
    ) -> LLMResponse:
        start_time = time.time()
        model_name = model or self.config["default_model"]
        
        model = self.genai.GenerativeModel(model_name)
        
        formatted_messages = "\n".join([f"{msg.role}: {msg.content}" for msg in messages])
        
        response = await model.generate_content_async(
            formatted_messages,
            generation_config=self.genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens or self.config["max_tokens"]
            )
        )
        
        latency_ms = (time.time() - start_time) * 1000
        
        return LLMResponse(
            content=response.text,
            model=model_name,
            provider=self.name,
            tokens_used=response.usage_metadata.total_token_count if hasattr(response, 'usage_metadata') else 0,
            cost=0.0,
            latency_ms=latency_ms
        )

    async def generate_stream(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> AsyncIterator[str]:
        model_name = model or self.config["default_model"]
        model = self.genai.GenerativeModel(model_name)
        
        formatted_messages = "\n".join([f"{msg.role}: {msg.content}" for msg in messages])
        
        response = await model.generate_content_async(
            formatted_messages,
            generation_config=self.genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens or self.config["max_tokens"]
            ),
            stream=True
        )
        
        async for chunk in response:
            if chunk.text:
                yield chunk.text

    async def count_tokens(self, text: str, model: Optional[str] = None) -> int:
        model_name = model or self.config["default_model"]
        model = self.genai.GenerativeModel(model_name)
        return model.count_tokens(text).total_tokens

    async def get_available_models(self) -> List[str]:
        return ["gemini-1.5-pro", "gemini-1.5-flash", "gemini-pro"]

    async def health_check(self) -> bool:
        try:
            model = self.genai.GenerativeModel(self.config["default_model"])
            await model.generate_content_async("test")
            return True
        except Exception:
            return False


class OpenAIProvider(LLMProvider):
    def __init__(self):
        super().__init__("openai", {
            "api_key": settings.openai_api_key,
            "default_model": settings.openai_model,
            "max_tokens": settings.openai_max_tokens
        })
        
        if not self.config["api_key"]:
            raise ValueError("OpenAI API key not configured")
        
        from openai import AsyncOpenAI
        self.client = AsyncOpenAI(api_key=self.config["api_key"])

    async def generate(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs: Any
    ) -> LLMResponse:
        start_time = time.time()
        model = model or self.config["default_model"]
        
        formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
        
        response = await self.client.chat.completions.create(
            model=model,
            messages=formatted_messages,
            temperature=temperature,
            max_tokens=max_tokens or self.config["max_tokens"]
        )
        
        latency_ms = (time.time() - start_time) * 1000
        tokens_used = response.usage.total_tokens
        
        return LLMResponse(
            content=response.choices[0].message.content,
            model=model,
            provider=self.name,
            tokens_used=tokens_used,
            cost=self.calculate_cost(tokens_used, model),
            latency_ms=latency_ms,
            metadata={"finish_reason": response.choices[0].finish_reason}
        )

    async def generate_stream(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> AsyncIterator[str]:
        model = model or self.config["default_model"]
        formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
        
        stream = await self.client.chat.completions.create(
            model=model,
            messages=formatted_messages,
            temperature=temperature,
            max_tokens=max_tokens or self.config["max_tokens"],
            stream=True
        )
        
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def count_tokens(self, text: str, model: Optional[str] = None) -> int:
        import tiktoken
        encoding = tiktoken.encoding_for_model(model or self.config["default_model"])
        return len(encoding.encode(text))

    async def get_available_models(self) -> List[str]:
        models = await self.client.models.list()
        return [model.id for model in models.data if "gpt" in model.id]

    async def health_check(self) -> bool:
        try:
            await self.client.chat.completions.create(
                model=self.config["default_model"],
                messages=[{"role": "user", "content": "test"}],
                max_tokens=10
            )
            return True
        except Exception:
            return False

    def calculate_cost(self, tokens: int, model: str) -> float:
        pricing = {
            "gpt-4-turbo-preview": {"input": 0.01, "output": 0.03},
            "gpt-4": {"input": 0.03, "output": 0.06},
            "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015}
        }
        
        if model in pricing:
            return (tokens / 1000) * (pricing[model]["input"] + pricing[model]["output"]) / 2
        return 0.0
