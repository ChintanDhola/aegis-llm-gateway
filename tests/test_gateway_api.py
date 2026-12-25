from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.middleware.rate_limiter import RateLimiter
from app.providers.base import BaseProviderAdapter, ProviderError, ProviderResult
from app.providers.router import ProviderRouter
from app.schemas import ChatCompletionRequest


class FailingAdapter(BaseProviderAdapter):
    name = "openai"

    async def generate(self, request: ChatCompletionRequest) -> ProviderResult:
        raise ProviderError("Simulated upstream outage")


class StubAnthropicAdapter(BaseProviderAdapter):
    name = "anthropic"

    async def generate(self, request: ChatCompletionRequest) -> ProviderResult:
        return ProviderResult(
            provider="anthropic",
            model="claude-3-5-haiku-latest",
            content="Hello from fallback provider",
            prompt_tokens=100,
            completion_tokens=50,
        )


def test_chat_completion_failover_and_budget_enforcement():
    app.state.router = ProviderRouter(
        adapters={
            "openai": FailingAdapter(),
            "anthropic": StubAnthropicAdapter(),
        },
        failure_threshold=2,
        recovery_seconds=30.0,
        max_retries=0,
        backoff_seconds=0.0,
    )
    app.state.rate_limiter = RateLimiter(redis_url=None)

    with TestClient(app) as client:
        # Configure team budget
        upsert = client.post(
            "/v1/admin/teams",
            headers={"X-Admin-Key": settings.admin_api_key},
            json={"team_id": "team-test", "monthly_budget_usd": 1.0, "rpm_limit": 5},
        )
        assert upsert.status_code == 200

        # Request should fail over from openai -> anthropic
        resp = client.post(
            "/v1/chat/completions",
            json={
                "team_id": "team-test",
                "model": "gpt-4o-mini",
                "messages": [{"role": "user", "content": "Ping"}],
                "provider_order": ["openai", "anthropic"],
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["provider"] == "anthropic"
        assert body["failover_attempts"] == 1
        assert body["cost_usd"] > 0

        # Health endpoint exposes circuit states
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        # Metrics endpoint exposes Prometheus output
        metrics = client.get("/metrics")
        assert metrics.status_code == 200
        assert "aegis_requests_total" in metrics.text
