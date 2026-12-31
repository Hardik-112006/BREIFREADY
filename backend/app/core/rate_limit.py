"""Simple in-memory sliding-window rate limiter for sensitive auth endpoints."""

from collections import defaultdict, deque
import threading
import time
from typing import Deque, Dict

from fastapi import HTTPException, status

_LOCK = threading.Lock()
_BUCKETS: Dict[str, Deque[float]] = defaultdict(deque)


def check_rate_limit(key: str, max_requests: int = 5, window_seconds: int = 60) -> None:
    """Enforce a per-key sliding-window rate limit, raising HTTP 429 when exceeded."""
    now = time.monotonic()
    cutoff = now - window_seconds
    with _LOCK:
        bucket = _BUCKETS[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait a minute before trying again.",
                headers={"Retry-After": str(window_seconds)},
            )
        bucket.append(now)


def reset_rate_limits() -> None:
    """Clear all rate-limit buckets (used by tests)."""
    with _LOCK:
        _BUCKETS.clear()
