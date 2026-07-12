"""Security middleware and abuse monitoring for FairNotice API."""

from __future__ import annotations

from typing import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security-focused HTTP response headers."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        # Restrict resources to same origin and explicitly allow local dev.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "connect-src 'self' http://localhost:5173 http://127.0.0.1:5173;"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=(), payment=()"
        )
        return response


class AbuseMonitor:
    """Track and surface blocked/flagged API-key activity.

    This is an in-memory monitor intended for pilot-scale observation. A
    production deployment would stream events to a SIEM or audit store.
    """

    def __init__(self) -> None:
        self._blocked_keys: set[str] = set()
        self._violation_counts: dict[str, int] = {}

    def record_violation(self, api_key: str, reason: str) -> None:
        """Record a security-policy violation for an API key."""
        self._violation_counts[api_key] = self._violation_counts.get(api_key, 0) + 1
        # Auto-block after repeated abuse (e.g., >10 violations in a session).
        if self._violation_counts[api_key] > 10:
            self._blocked_keys.add(api_key)

    def is_blocked(self, api_key: str) -> bool:
        return api_key in self._blocked_keys

    def summary(self) -> dict[str, list[dict[str, str]] | list[str]]:
        return {
            "blocked_keys": sorted(self._blocked_keys),
            "violation_counts": [
                {"api_key": key, "count": str(count)}
                for key, count in sorted(
                    self._violation_counts.items(), key=lambda x: x[1], reverse=True
                )
            ],
        }

    def reset(self) -> None:
        self._blocked_keys.clear()
        self._violation_counts.clear()


_abuse_monitor = AbuseMonitor()


def get_abuse_monitor() -> AbuseMonitor:
    """Return the global abuse monitor instance."""
    return _abuse_monitor
