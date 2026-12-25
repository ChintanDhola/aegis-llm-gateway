import httpx

from app.providers.base import BaseProviderAdapter, ProviderError, ProviderResult
from app.schemas import ChatCompletionRequest


class OllamaAdapter(BaseProviderAdapter):
    name = "ollama"

    def __init__(self, base_url: str, timeout: float = 45.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def generate(self, request: ChatCompletionRequest) -> ProviderResult:
        payload = {
            "model": request.model,
            "messages": [m.model_dump() for m in request.messages],
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_tokens,
            },
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}/api/chat", json=payload)
            if resp.status_code >= 400:
                raise ProviderError(f"Ollama HTTP {resp.status_code}: {resp.text[:250]}")
            data = resp.json()

        return ProviderResult(
            provider=self.name,
            model=data.get("model", request.model),
            content=data.get("message", {}).get("content", ""),
            prompt_tokens=int(data.get("prompt_eval_count", 0)),
            completion_tokens=int(data.get("eval_count", 0)),
        )
