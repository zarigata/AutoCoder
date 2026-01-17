from abc import ABC, abstractmethod
from typing import AsyncIterator, Dict, List, Optional, Any
from pydantic import BaseModel


class Message(BaseModel):
    role: str
    content: str
    metadata: Optional[Dict[str, Any]] = None


class LLMResponse(BaseModel):
    content: str
    model: str
    provider: str
    tokens_used: int
    cost: float
    latency_ms: float
    metadata: Optional[Dict[str, Any]] = None


class LLMProvider(ABC):
    def __init__(self, name: str, config: Dict[str, Any]):
        self.name = name
        self.config = config

    @abstractmethod
    async def generate(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs: Any
    ) -> LLMResponse:
        pass

    @abstractmethod
    async def generate_stream(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> AsyncIterator[str]:
        pass

    @abstractmethod
    async def count_tokens(self, text: str, model: Optional[str] = None) -> int:
        pass

    @abstractmethod
    async def get_available_models(self) -> List[str]:
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        pass

    def calculate_cost(self, tokens: int, model: str) -> float:
        return 0.0

    def supports_streaming(self) -> bool:
        return True

    def supports_function_calling(self) -> bool:
        return False
