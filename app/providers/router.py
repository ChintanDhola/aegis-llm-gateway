import asyncio
import time

from app.observability.metrics import CIRCUIT_STATE_GAUGE, FAILOVER_COUNTER, STATE_TO_VALUE
from app.providers.base import BaseProviderAdapter, ProviderError, ProviderResult
from app.resiliency.circuit_breaker import CircuitBreaker
from app.schemas import ChatCompletionRequest


class AllProvidersFailedError(Exception):
    pass


class ProviderRouter:
    def __init__(
        self,
        adapters: dict[str, BaseProviderAdapter],
        *,
        failure_threshold: int = 3,
        recovery_seconds: float = 30.0,
        max_retries: int = 2,
        backoff_seconds: float = 0.5,
    ):
        self.adapters = adapters
        self.breakers = {
            name: CircuitBreaker(failure_threshold=failure_threshold, recovery_seconds=recovery_seconds)
            for name in adapters
        }
        self.max_retries = max(0, max_retries)
        self.backoff_seconds = max(0.0, backoff_seconds)
        self.default_order = list(adapters.keys())

    def get_states(self) -> dict[str, str]:
        states = {}
        for name, breaker in self.breakers.items():
            state_val = breaker.state.value
            states[name] = state_val
            CIRCUIT_STATE_GAUGE.labels(provider=name).set(STATE_TO_VALUE[state_val])
        return states

    async def route(self, request: ChatCompletionRequest) -> tuple[ProviderResult, float, int]:
        order = request.provider_order or self.default_order
        errors: list[str] = []
        attempts = 0
        previous_provider: str | None = None

        for provider_name in order:
            adapter = self.adapters.get(provider_name)
            breaker = self.breakers.get(provider_name)
            if adapter is None or breaker is None:
                errors.append(f"{provider_name}: unknown provider")
                continue

            if not breaker.allow_request():
                errors.append(f"{provider_name}: circuit open")
                CIRCUIT_STATE_GAUGE.labels(provider=provider_name).set(STATE_TO_VALUE[breaker.state.value])
                continue

            if previous_provider is not None:
                FAILOVER_COUNTER.labels(from_provider=previous_provider, to_provider=provider_name).inc()

            for retry in range(self.max_retries + 1):
                started = time.perf_counter()
                try:
                    result = await adapter.generate(request)
                    latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                    breaker.record_success()
                    CIRCUIT_STATE_GAUGE.labels(provider=provider_name).set(STATE_TO_VALUE[breaker.state.value])
                    return result, latency_ms, attempts
                except (ProviderError, Exception) as exc:
                    attempts += 1
                    breaker.record_failure()
                    CIRCUIT_STATE_GAUGE.labels(provider=provider_name).set(STATE_TO_VALUE[breaker.state.value])
                    errors.append(f"{provider_name} (try {retry + 1}): {exc}")
                    if retry < self.max_retries and breaker.allow_request():
                        await asyncio.sleep(self.backoff_seconds * (2 ** retry))
                    else:
                        break

            previous_provider = provider_name

        raise AllProvidersFailedError("All providers failed: " + " | ".join(errors))
