from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(..., min_length=1)


class ChatCompletionRequest(BaseModel):
    team_id: str = Field(..., min_length=1, max_length=64)
    model: str = Field(..., min_length=1, max_length=128)
    messages: list[ChatMessage] = Field(..., min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, ge=1, le=16384)
    provider_order: Optional[list[Literal["openai", "anthropic", "ollama"]]] = None


class TokenUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatCompletionResponse(BaseModel):
    id: str
    provider: str
    model: str
    content: str
    usage: TokenUsage
    cost_usd: float
    latency_ms: float
    failover_attempts: int = 0


class TeamBudgetCreate(BaseModel):
    team_id: str = Field(..., min_length=1, max_length=64)
    monthly_budget_usd: float = Field(..., gt=0)
    rpm_limit: int = Field(default=60, gt=0)


class TeamBudgetResponse(BaseModel):
    team_id: str
    monthly_budget_usd: float
    spent_usd: float
    remaining_usd: float
    rpm_limit: int
    updated_at: datetime


class HealthResponse(BaseModel):
    status: str
    providers: dict[str, str]
