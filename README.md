# Aegis LLM Gateway

A starter production-style LLM infrastructure proxy built with **FastAPI**, **SQLAlchemy / PostgreSQL**, **Redis (Lua atomic rate limiting)**, **OpenTelemetry**, **Prometheus**, and **Grafana**, supporting **OpenAI**, **Anthropic**, and local **Ollama** models.

> **Note:** This archive is a clean, newly generated scaffold implementing the Aegis LLM Gateway architecture (placeholder pricing values in `app/services/pricing.py` should be updated to match your provider billing agreements before production use).

## Features
- **Multi-provider routing & failover** across OpenAI, Anthropic, and local Ollama adapters
- **Circuit breakers & exponential backoff retries** per upstream provider
- **Atomic Redis Lua rate limiting** per team (with in-memory fallback for local tests)
- **Per-team budget governance & tiered pricing** backed by SQLAlchemy + PostgreSQL (SQLite default for tests)
- **Observability** via Prometheus `/metrics`, pre-provisioned Grafana dashboard, and OpenTelemetry tracing
- **Automated unit & API tests** (`pytest`) + **Docker Compose** deployment

## Quick Start
```bash
cp .env.example .env
docker compose up --build -d
```

Create or update a team budget:
```bash
curl -X POST http://localhost:8000/v1/admin/teams \
  -H "Content-Type: application/json" \
  -H "X-Admin-Key: change-me-admin-key" \
  -d '{"team_id":"ml-platform","monthly_budget_usd":25.0,"rpm_limit":30}'
```

Send a chat completion request:
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "team_id": "ml-platform",
    "model": "gpt-4o-mini",
    "messages": [{"role": "user", "content": "Summarize circuit breakers in one sentence."}],
    "provider_order": ["openai", "anthropic", "ollama"]
  }'
```

See `docs/ARCHITECTURE.md` and `docs/DEPLOYMENT.md` for architecture diagrams and operational details.
