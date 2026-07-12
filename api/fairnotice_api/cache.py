"""In-memory cache stub for hot rulesets and performance-sensitive data.

This module provides a Redis-like interface backed by an in-memory dictionary.
In production it is intended to be swapped for a managed Redis cluster without
changing caller code.
"""

from __future__ import annotations

import time
from typing import Any


class Cache:
    """Simple key-value cache with optional TTL and hit/miss statistics."""

    def __init__(self) -> None:
        self._data: dict[str, tuple[Any, float | None]] = {}
        self._hits: int = 0
        self._misses: int = 0

    def get(self, key: str) -> Any | None:
        """Return the cached value or None if missing or expired."""
        entry = self._data.get(key)
        if entry is None:
            self._misses += 1
            return None
        value, expires_at = entry
        if expires_at is not None and time.time() > expires_at:
            self._delete(key)
            self._misses += 1
            return None
        self._hits += 1
        return value

    def set(
        self,
        key: str,
        value: Any,
        ttl_seconds: float | None = None,
    ) -> None:
        """Store a value with an optional time-to-live in seconds."""
        expires_at = time.time() + ttl_seconds if ttl_seconds is not None else None
        self._data[key] = (value, expires_at)

    def delete(self, key: str) -> bool:
        """Remove a key from the cache. Returns True if it existed."""
        return self._delete(key)

    def _delete(self, key: str) -> bool:
        if key in self._data:
            del self._data[key]
            return True
        return False

    def clear(self) -> None:
        """Clear all cached data and reset statistics."""
        self._data.clear()
        self._hits = 0
        self._misses = 0

    def stats(self) -> dict[str, int | float]:
        """Return cache statistics."""
        total = self._hits + self._misses
        return {
            "hits": self._hits,
            "misses": self._misses,
            "total": total,
            "hit_rate": self._hits / total if total > 0 else 0.0,
            "entries": len(self._data),
        }


_default_cache: Cache | None = None


def get_cache() -> Cache:
    """Return the global cache instance."""
    global _default_cache
    if _default_cache is None:
        _default_cache = Cache()
    return _default_cache


def reset_cache() -> None:
    """Reset the global cache — intended for tests."""
    global _default_cache
    _default_cache = None


def cache_key(*parts: str) -> str:
    """Build a consistent cache key from parts."""
    return ":".join(parts)
