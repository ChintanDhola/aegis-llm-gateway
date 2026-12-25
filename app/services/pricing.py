from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPricing:
    input_per_1k: float
    output_per_1k: float
    # Optional tiered multiplier applied when prompt tokens exceed tier_threshold
    tier_threshold_tokens: int = 0
    tier_multiplier: float = 1.0


# Placeholder/configurable USD per 1K tokens; update to match your provider billing contracts.
MODEL_PRICING_TABLE: dict[str, ModelPricing] = {
    "gpt-4o-mini": ModelPricing(input_per_1k=0.00015, output_per_1k=0.00060),
    "gpt-4o": ModelPricing(
    input_per_1k=0.0025,
    output_per_1k=0.010,
    tier_threshold_tokens=100_000,
    tier_multiplier=1.25,
    ),
    "claude-3-5-sonnet-latest": ModelPricing(
    input_per_1k=0.003,
    output_per_1k=0.015,
    tier_threshold_tokens=100_000,
    tier_multiplier=1.2,
    ),
    "claude-3-5-haiku-latest": ModelPricing(input_per_1k=0.0008, output_per_1k=0.004),
    "llama3.2": ModelPricing(input_per_1k=0.0, output_per_1k=0.0),
}

DEFAULT_FALLBACK_PRICING = ModelPricing(input_per_1k=0.002, output_per_1k=0.006)


def estimate_cost_usd(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    pricing_table: dict[str, ModelPricing] | None = None,
) -> float:
    table = pricing_table or MODEL_PRICING_TABLE
    pricing = table.get(model, DEFAULT_FALLBACK_PRICING)

    multiplier = 1.0
    if pricing.tier_threshold_tokens > 0 and prompt_tokens > pricing.tier_threshold_tokens:
        multiplier = pricing.tier_multiplier

    input_cost = (max(0, prompt_tokens) / 1000.0) * pricing.input_per_1k * multiplier
    output_cost = (max(0, completion_tokens) / 1000.0) * pricing.output_per_1k * multiplier
    return round(input_cost + output_cost, 8)
