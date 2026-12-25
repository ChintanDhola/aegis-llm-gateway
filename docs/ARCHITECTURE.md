# Architecture Overview

Aegis LLM Gateway sits between internal applications and upstream LLM providers (OpenAI, Anthropic, and local Ollama), providing unified routing, budget governance, atomic rate limiting, resiliency, and observability.

```mermaid
flowchart LR
    Client[Client App] --> GW[FastAPI Gateway]
    GW --> Budget[Budget Governance<br/>SQLAlchemy / PostgreSQL]
    GW --> RL[Atomic Rate Limiter<br/>Redis Lua]
    GW --> Router[Provider Router<br/>Retries & Circuit Breakers]
    Router --> OAI[OpenAI Adapter]
    Router --> ANT[Anthropic Adapter]
    Router --> OLL[Ollama Adapter]
    GW --> OTEL[OpenTelemetry Traces]
    GW --> PROM[Prometheus /metrics]
    PROM --> GRAF[Grafana Dashboard]
```

## Request Lifecycle
1. **Budget check:** Verifies `spent_usd < monthly_budget_usd` for `team_id` in PostgreSQL/SQLite. Returns HTTP `402` if exhausted.
2. **Rate limit check:** Executes an atomic Redis Lua fixed-window script per team. Falls back gracefully to an in-memory sliding window when Redis is unavailable. Returns HTTP `429` with `Retry-After` if exceeded.
3. **Failover routing:** Iterates through `provider_order`, skipping providers with open circuit breakers, applying exponential backoff retries, and recording failover counts.
4. **Tiered pricing & ledger write:** Estimates token spend with optional long-context tier multipliers and persists an immutable row to `usage_ledger`.
5. **Telemetry:** Emits OpenTelemetry spans and Prometheus counters/histograms for latency, token throughput, spend, and circuit breaker state.
