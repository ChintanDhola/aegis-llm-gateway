import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Response, status
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy.orm import Session

from app.config import settings
from app.db.database import get_db, init_db
from app.middleware.rate_limiter import RateLimiter, RateLimitExceeded
from app.observability.metrics import (
    COST_COUNTER,
    REQUEST_COUNTER,
    REQUEST_LATENCY,
    TOKEN_COUNTER,
)
from app.observability.telemetry import configure_telemetry
from app.providers.anthropic_adapter import AnthropicAdapter
from app.providers.ollama_adapter import OllamaAdapter
from app.providers.openai_adapter import OpenAIAdapter
from app.providers.router import AllProvidersFailedError, ProviderRouter
from app.schemas import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    HealthResponse,
    TeamBudgetCreate,
    TeamBudgetResponse,
    TokenUsage,
)
from app.services.budget import (
    BudgetExceededError,
    enforce_budget,
    get_or_create_team_budget,
    record_usage,
)
from app.services.pricing import estimate_cost_usd


def build_default_router() -> ProviderRouter:
    return ProviderRouter(
        adapters={
            "openai": OpenAIAdapter(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
                timeout=settings.request_timeout_seconds,
            ),
            "anthropic": AnthropicAdapter(
                api_key=settings.anthropic_api_key,
                base_url=settings.anthropic_base_url,
                timeout=settings.request_timeout_seconds,
            ),
            "ollama": OllamaAdapter(
                base_url=settings.ollama_base_url,
                timeout=settings.request_timeout_seconds,
            ),
        },
        failure_threshold=settings.circuit_failure_threshold,
        recovery_seconds=settings.circuit_recovery_seconds,
        max_retries=settings.max_retries,
        backoff_seconds=settings.retry_backoff_seconds,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_telemetry()
    init_db()
    if not hasattr(app.state, "router"):
        app.state.router = build_default_router()
    if not hasattr(app.state, "rate_limiter"):
        app.state.rate_limiter = RateLimiter(redis_url=settings.redis_url)
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
FastAPIInstrumentor.instrument_app(app)


def require_admin(x_admin_key: str = Header(default="")) -> None:
    if x_admin_key != settings.admin_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin API key")


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", providers=app.state.router.get_states())


@app.get("/metrics")
def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/v1/admin/teams", response_model=TeamBudgetResponse, dependencies=[Depends(require_admin)])
def upsert_team_budget(payload: TeamBudgetCreate, db: Session = Depends(get_db)) -> TeamBudgetResponse:
    budget = get_or_create_team_budget(
        db,
        payload.team_id,
        default_monthly_budget=payload.monthly_budget_usd,
        default_rpm_limit=payload.rpm_limit,
    )
    budget.monthly_budget_usd = payload.monthly_budget_usd
    budget.rpm_limit = payload.rpm_limit
    db.commit()
    db.refresh(budget)
    return TeamBudgetResponse(
        team_id=budget.team_id,
        monthly_budget_usd=budget.monthly_budget_usd,
        spent_usd=budget.spent_usd,
        remaining_usd=round(max(0.0, budget.monthly_budget_usd - budget.spent_usd), 8),
        rpm_limit=budget.rpm_limit,
        updated_at=budget.updated_at,
    )


@app.get("/v1/admin/teams/{team_id}", response_model=TeamBudgetResponse, dependencies=[Depends(require_admin)])
def get_team_budget(team_id: str, db: Session = Depends(get_db)) -> TeamBudgetResponse:
    budget = get_or_create_team_budget(db, team_id)
    return TeamBudgetResponse(
        team_id=budget.team_id,
        monthly_budget_usd=budget.monthly_budget_usd,
        spent_usd=budget.spent_usd,
        remaining_usd=round(max(0.0, budget.monthly_budget_usd - budget.spent_usd), 8),
        rpm_limit=budget.rpm_limit,
        updated_at=budget.updated_at,
    )


@app.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(
    payload: ChatCompletionRequest,
    db: Session = Depends(get_db),
) -> ChatCompletionResponse:
    request_id = f"req_{uuid.uuid4().hex[:16]}"

    # 1. Budget governance check
    try:
        budget = enforce_budget(db, payload.team_id)
    except BudgetExceededError as exc:
        REQUEST_COUNTER.labels(
            team_id=payload.team_id, provider="none", model=payload.model, status="budget_blocked"
        ).inc()
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc))

        # 2. Atomic per-team rate limit check
    try:
        app.state.rate_limiter.check(payload.team_id, budget.rpm_limit)
    except RateLimitExceeded as exc:
        REQUEST_COUNTER.labels(
            team_id=payload.team_id, provider="none", model=payload.model, status="rate_limited"
        ).inc()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
            headers={"Retry-After": str(exc.retry_after_seconds)},
        )

        # 3. Route across providers with retries & circuit breakers
    try:
        result, latency_ms, failover_attempts = await app.state.router.route(payload)
    except AllProvidersFailedError as exc:
        REQUEST_COUNTER.labels(team_id=payload.team_id, provider="all", model=payload.model, status="error").inc()
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))

        # 4. Tiered pricing + ledger persistence
    cost_usd = estimate_cost_usd(result.model, result.prompt_tokens, result.completion_tokens)
    record_usage(
        db,
        request_id=request_id,
        team_id=payload.team_id,
        provider=result.provider,
        model=result.model,
        prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
        cost_usd=cost_usd,
        latency_ms=latency_ms,
        status="ok",
    )

    # 5. Prometheus observability
    REQUEST_COUNTER.labels(team_id=payload.team_id, provider=result.provider, model=payload.model, status="ok").inc()
    REQUEST_LATENCY.labels(provider=result.provider).observe(latency_ms / 1000.0)
    TOKEN_COUNTER.labels(team_id=payload.team_id, provider=result.provider, token_type="prompt").inc(
        result.prompt_tokens
    )
    TOKEN_COUNTER.labels(team_id=payload.team_id, provider=result.provider, token_type="completion").inc(
        result.completion_tokens
    )
    COST_COUNTER.labels(team_id=payload.team_id, provider=result.provider).inc(cost_usd)
    return ChatCompletionResponse(
        id=request_id,
        provider=result.provider,
        model=result.model,
        content=result.content,
        usage=TokenUsage(
            prompt_tokens=result.prompt_tokens,
            completion_tokens=result.completion_tokens,
            total_tokens=result.prompt_tokens + result.completion_tokens,
        ),
        cost_usd=cost_usd,
        latency_ms=latency_ms,
        failover_attempts=failover_attempts,
    )
