from prometheus_client import Counter, Gauge, Histogram

REQUEST_COUNTER = Counter(
    "aegis_requests_total",
    "Total LLM gateway requests",
    ["team_id", "provider", "model", "status"],
)

FAILOVER_COUNTER = Counter(
    "aegis_failovers_total",
    "Total provider failover attempts",
    ["from_provider", "to_provider"],
)

TOKEN_COUNTER = Counter(
    "aegis_tokens_total",
    "Total tokens processed",
    ["team_id", "provider", "token_type"],
)

COST_COUNTER = Counter(
    "aegis_cost_usd_total",
    "Cumulative estimated LLM cost in USD",
    ["team_id", "provider"],
)

REQUEST_LATENCY = Histogram(
    "aegis_request_latency_seconds",
    "Latency of upstream LLM requests in seconds",
    ["provider"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0),
)

CIRCUIT_STATE_GAUGE = Gauge(
    "aegis_circuit_state",
    "Circuit breaker state per provider (0=closed, 1=half_open, 2=open)",
    ["provider"],
)

STATE_TO_VALUE = {"closed": 0, "half_open": 1, "open": 2}
