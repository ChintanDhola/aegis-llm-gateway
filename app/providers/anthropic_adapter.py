import httpx

from app.providers.base import BaseProviderAdapter, ProviderError, ProviderResult
from app.schemas import ChatCompletionRequest


class AnthropicAdapter(BaseProviderAdapter):
    name = "anthropic"

    def __init__(self, api_key: str, base_url: str, timeout: float = 45.0):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def generate(self, request: ChatCompletionRequest) -> ProviderResult:
        if not self.api_key:
            raise ProviderError("ANTHROPIC_API_KEY is not configured.")

        system_parts = [m.content for m in request.messages if m.role == "system"]
        convo = [{"role": m.role, "content": m.content} for m in request.messages if m.role != "system"]

        payload = {
            "model": request.model,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "messages": convo,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}/messages", json=payload, headers=headers)
            if resp.status_code >= 400:
                raise ProviderError(f"Anthropic HTTP {resp.status_code}: {resp.text[:250]}")
            data = resp.json()

        usage = data.get("usage", {})
        text_blocks = [b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"]
        return ProviderResult(
            provider=self.name,
            model=data.get("model", request.model),
            content="".join(text_blocks),
            prompt_tokens=int(usage.get("input_tokens", 0)),
            completion_tokens=int(usage.get("output_tokens", 0)),
        )
