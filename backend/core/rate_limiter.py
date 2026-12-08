import math
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    reset_seconds: int
    retry_after_seconds: int


class SlidingWindowRateLimiter:
    """Thread-safe sliding window rate limiter keyed by client identifier and bucket."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        if max_requests < 1:
            raise ValueError("max_requests must be at least 1")
        if window_seconds < 1:
            raise ValueError("window_seconds must be at least 1")

        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, limit: int | None = None) -> RateLimitResult:
        effective_limit = limit if limit is not None else self.max_requests
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            timestamps = self._buckets.setdefault(key, deque())
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= effective_limit:
                oldest = timestamps[0]
                retry_after = max(1, math.ceil((oldest + self.window_seconds) - now))
                return RateLimitResult(
                    allowed=False,
                    limit=effective_limit,
                    remaining=0,
                    reset_seconds=retry_after,
                    retry_after_seconds=retry_after,
                )

            timestamps.append(now)
            remaining = max(0, effective_limit - len(timestamps))
            reset_seconds = self.window_seconds
            if timestamps:
                reset_seconds = max(1, math.ceil((timestamps[0] + self.window_seconds) - now))

            return RateLimitResult(
                allowed=True,
                limit=effective_limit,
                remaining=remaining,
                reset_seconds=reset_seconds,
                retry_after_seconds=0,
            )

    def reset(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._buckets.clear()
            else:
                self._buckets.pop(key, None)
