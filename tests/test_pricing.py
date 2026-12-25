from app.services.pricing import estimate_cost_usd


def test_standard_pricing():
    cost = estimate_cost_usd("gpt-4o-mini", prompt_tokens=1000, completion_tokens=1000)
    assert cost == 0.00075


def test_tiered_pricing_multiplier_applies():
    below = estimate_cost_usd("gpt-4o", prompt_tokens=100_000, completion_tokens=0)
    above = estimate_cost_usd("gpt-4o", prompt_tokens=100_001, completion_tokens=0)
    assert above > below * 1.24


def test_local_ollama_is_free():
    assert estimate_cost_usd("llama3.2", prompt_tokens=5000, completion_tokens=2000) == 0.0
