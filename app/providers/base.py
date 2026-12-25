from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.schemas import ChatCompletionRequest


class ProviderError(Exception):
    pass


@dataclass
class ProviderResult:
    provider: str
    model: str
    content: str
    prompt_tokens: int
    completion_tokens: int


class BaseProviderAdapter(ABC):
    name: str

    @abstractmethod
    async def generate(self, request: ChatCompletionRequest) -> ProviderResult:
        raise NotImplementedError
