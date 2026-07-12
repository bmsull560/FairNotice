"""Source change monitoring for the FairNotice legal-answer architecture.

The change monitor polls configurable source feeds (Federal Register, USC/GPO,
Regulations.gov, state statute APIs, etc.) and emits structured change events.
For the pilot, a mock feed is provided for deterministic testing; production
adapters can be registered without changing the core engine.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Protocol

from pydantic import BaseModel, Field


class ChangeEvent(BaseModel):
    """A detected change in an underlying legal source."""

    event_id: str
    source_citation: str
    rule_id: str | None = None
    old_version: str | None = None
    new_version: str | None = None
    change_type: str = "amendment"  # amendment, repeal, new_interpretation, etc.
    description: str
    detected_at: datetime
    applied_at: datetime | None = None


class SourceFeed(Protocol):
    """Protocol for a source feed adapter."""

    def name(self) -> str: ...

    def check(self) -> list[ChangeEvent]: ...


class MockSourceFeed:
    """In-memory feed for testing and demos."""

    def __init__(self, name: str = "mock") -> None:
        self._name = name
        self._queued: list[ChangeEvent] = []

    def name(self) -> str:
        return self._name

    def queue(self, event: ChangeEvent) -> None:
        """Queue an event to be returned on the next check."""
        self._queued.append(event)

    def check(self) -> list[ChangeEvent]:
        """Return and clear queued events."""
        events = list(self._queued)
        self._queued.clear()
        return events


class ChangeMonitor:
    """Polls source feeds and maintains a log of detected change events."""

    def __init__(self) -> None:
        self._feeds: list[SourceFeed] = []
        self._pending: list[ChangeEvent] = []
        self._applied: list[ChangeEvent] = []

    def register_feed(self, feed: SourceFeed) -> None:
        """Register a source feed adapter."""
        self._feeds.append(feed)

    def check_all(self) -> list[ChangeEvent]:
        """Poll every feed and return newly detected events."""
        new_events: list[ChangeEvent] = []
        for feed in self._feeds:
            for event in feed.check():
                event.detected_at = datetime.now(timezone.utc)
                new_events.append(event)
        self._pending.extend(new_events)
        return new_events

    def pending_events(self) -> list[ChangeEvent]:
        """Return events that have not yet been applied."""
        return list(self._pending)

    def simulate(self, event: ChangeEvent) -> None:
        """Inject a simulated change event for testing."""
        event.detected_at = datetime.now(timezone.utc)
        self._pending.append(event)

    def mark_applied(self, event_id: str) -> ChangeEvent | None:
        """Move an event from pending to applied."""
        for idx, event in enumerate(self._pending):
            if event.event_id == event_id:
                self._pending.pop(idx)
                event.applied_at = datetime.now(timezone.utc)
                self._applied.append(event)
                return event
        return None

    def applied_events(self) -> list[ChangeEvent]:
        """Return the full audit log of applied changes."""
        return list(self._applied)

    def reset(self) -> None:
        """Clear all feeds, pending, and applied events — intended for tests."""
        self._feeds.clear()
        self._pending.clear()
        self._applied.clear()


# Global monitor instance used by the API.
_default_monitor: ChangeMonitor | None = None


def get_default_monitor() -> ChangeMonitor:
    """Return the singleton change monitor, creating it on first call."""
    global _default_monitor
    if _default_monitor is None:
        _default_monitor = ChangeMonitor()
    return _default_monitor


def reset_default_monitor() -> None:
    """Reset the singleton change monitor."""
    global _default_monitor
    _default_monitor = None
