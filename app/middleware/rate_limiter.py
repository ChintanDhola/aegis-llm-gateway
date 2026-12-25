import time
import threading
from collections import defaultdict, deque

import redis


# Atomic fixed-window counter with TTL using Redis Lua scripting.
ATOMIC_RATE_LIMIT_LUA = """
local key = KEYS[1]
local limit = tonumber(ARGV[1])
local window_seconds = tonumber(ARGV[2])

local current = redis.call("INCR", key)
if current == 1 then
    redis.call("EXPIRE", key, window_seconds)
end

local ttl = redis.call("TTL", key)
if current > limit then
    return {0, current, ttl}
end
return {1, current, ttl}
"""


class RateLimitExceeded(Exception):
    def __init__(self, team_id: str, retry_after_seconds: int):
        self.team_id = team_id
        self.retry_after_seconds = max(1, retry_after_seconds)
        super().__init__(f"Rate limit exceeded for team '{team_id}'. Retry after {self.retry_after_seconds}s.")


class RateLimiter:
    """Redis-backed atomic rate limiter with an in-memory fallback for unit tests/local dev."""

    def __init__(self, redis_url: str | None = None, window_seconds: int = 60):
        self.window_seconds = window_seconds
        self._redis = None
        self._lua_sha = None
        self._lock = threading.Lock()
        self._local_windows: dict[str, deque[float]] = defaultdict(deque)

        if redis_url:
            try:
                client = redis.from_url(redis_url, decode_responses=True, socket_connect_timeout=1.5)
                client.ping()
                self._redis = client
                self._lua_sha = client.script_load(ATOMIC_RATE_LIMIT_LUA)
            except Exception:
                self._redis = None

    @property
    def backend(self) -> str:
        return "redis" if self._redis is not None else "memory"

    def check(self, team_id: str, limit: int) -> None:
        if self._redis is not None:
            bucket = int(time.time() // self.window_seconds)
            key = f"aegis:rl:{team_id}:{bucket}"
            try:
                allowed, _, ttl = self._redis.evalsha(self._lua_sha, 1, key, limit, self.window_seconds)
                if int(allowed) == 0:
                    raise RateLimitExceeded(team_id, int(ttl))
                return
            except RateLimitExceeded:
                raise
            except Exception:
                # Fall through to in-memory limiter if Redis transiently drops.
                pass

        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            dq = self._local_windows[team_id]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = int(self.window_seconds - (now - dq[0])) + 1
                raise RateLimitExceeded(team_id, retry_after)
            dq.append(now)
