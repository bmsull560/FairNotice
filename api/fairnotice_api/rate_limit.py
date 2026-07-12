"""In-memory sliding-window rate limiter."""

import time
from collections import deque

from fastapi import HTTPException, status

from .config import RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW_SECONDS
from .security import get_abuse_monitor

# api_key -> deque of request timestamps
_buckets: dict[str, deque[float]] = {}


def check_rate_limit(api_key: str) -> None:
    """Enforce the per-key request rate limit.

    Raises HTTPException(429) if the key has exceeded the configured number of
    requests within the sliding window.
    """
    now = time.time()
    window = _buckets.get(api_key, deque())

    # Drop timestamps outside the current window.
    while window and now - window[0] >= RATE_LIMIT_WINDOW_SECONDS:
        window.popleft()

    if len(window) >= RATE_LIMIT_REQUESTS:
        get_abuse_monitor().record_violation(api_key, "rate_limit_exceeded")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
        )

    window.append(now)
    _buckets[api_key] = window


def reset_buckets() -> None:
    """Clear all rate-limit buckets. Intended for tests."""
    _buckets.clear()
