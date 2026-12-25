import httpx

from app.providers.base import BaseProviderAdapter, ProviderError, ProviderResult
from app.schemas import ChatCompletionRequest


class OpenAIAdapter(BaseProviderAdapter):
    name = "openai"

    def __init__(self, api_key: str, base_url: str, timeout: float = 45.0):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def generate(self, request: ChatCompletionRequest) -> ProviderResult:
        if not self.api_key:
            raise ProviderError("OPENAI_API_KEY is not configured.")

        payload = {
            "model": request.model,
            "messages": [m.model_dump() for m in request.messages],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            if resp.status_code >= 400:
                raise ProviderError(f"OpenAI HTTP {resp.status_code}: {resp.text[:250]}")
            data = resp.json()

        usage = data.get("usage", {})
        return ProviderResult(
            provider=self.name,
            model=data.get("model", request.model),
            content=data["choices"][0]["message"]["content"],
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
        )
