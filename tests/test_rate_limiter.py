import pytest

from app.middleware.rate_limiter import RateLimiter, RateLimitExceeded


def test_memory_rate_limiter_blocks_over_limit():
    limiter = RateLimiter(redis_url=None, window_seconds=60)
    assert limiter.backend == "memory"
    limiter.check("team-alpha", limit=2)
    limiter.check("team-alpha", limit=2)

    with pytest.raises(RateLimitExceeded):
        limiter.check("team-alpha", limit=2)
