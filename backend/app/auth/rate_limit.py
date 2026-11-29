"""Sliding-window rate limiter for authentication endpoints."""

import threading
import time
from collections import defaultdict, deque

from app.auth.exceptions import RateLimitExceededError


class AuthRateLimiter:
    """Thread-safe per-key sliding-window rate limiter."""

    def __init__(self, *, window_seconds: int = 60) -> None:
        self._window_seconds = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check_and_record(self, key: str, *, limit: int) -> None:
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            bucket = self._events[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                raise RateLimitExceededError()
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()
