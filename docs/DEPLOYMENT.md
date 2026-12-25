# Deployment Guide

## 1. Local Docker Compose
```bash
cp .env.example .env
# Fill in OPENAI_API_KEY and/or ANTHROPIC_API_KEY in .env
docker compose up --build -d
```

To include a local Ollama container:
```bash
docker compose --profile local-llm up --build -d
```

## 2. Service Endpoints
- **Gateway API:** `http://localhost:8000`
- **Interactive OpenAPI Docs:** `http://localhost:8000/docs`
- **Prometheus Metrics:** `http://localhost:8000/metrics`
- **Prometheus UI:** `http://localhost:9090`
- **Grafana UI:** `http://localhost:3000` (`admin` / `admin`)

## 3. Running Tests Locally
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -v
```
