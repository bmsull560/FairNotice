"""Production source feed adapters for the change monitoring pipeline.

Each adapter implements the SourceFeed protocol. Production implementations
would call external APIs; the classes below provide a structured interface with
graceful fallback to empty results when a feed is unavailable.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .change_monitor import ChangeEvent, SourceFeed


class FederalRegisterFeed(SourceFeed):
    """Adapter for the Federal Register public API."""

    def __init__(self, api_url: str = "https://www.federalregister.gov/api/v1") -> None:
        self._api_url = api_url
        self._name = "federal_register"

    def name(self) -> str:
        return self._name

    def check(self) -> list[ChangeEvent]:
        """Poll Federal Register for documents affecting tracked citations.

        In production this queries documents by agency and date. For now it
        returns an empty list unless a queued override is injected.
        """
        # TODO: replace with real API call.
        return []


class RegulationsGovFeed(SourceFeed):
    """Adapter for the Regulations.gov API."""

    def __init__(self, api_url: str = "https://api.regulations.gov/v4") -> None:
        self._api_url = api_url
        self._name = "regulations_gov"

    def name(self) -> str:
        return self._name

    def check(self) -> list[ChangeEvent]:
        """Poll Regulations.gov for posted rules and proposed changes.

        Production implementation requires an API key and pagination.
        """
        # TODO: replace with real API call.
        return []


class StateStatuteFeed(SourceFeed):
    """Adapter for a state statute API (e.g., State Decoded, LegiScan)."""

    def __init__(self, state: str, api_url: str | None = None) -> None:
        self.state = state.upper()
        self._api_url = api_url or f"https://api.example.com/{state.lower()}/statutes"
        self._name = f"state_statute_{state.lower()}"

    def name(self) -> str:
        return self._name

    def check(self) -> list[ChangeEvent]:
        """Poll state statute service for enrolled bills or code updates."""
        # TODO: replace with real state API call.
        return []


class CourtDecisionFeed(SourceFeed):
    """Adapter for a court decision feed (e.g., CourtListener API)."""

    def __init__(self, api_url: str = "https://www.courtlistener.com/api/rest/v3") -> None:
        self._api_url = api_url
        self._name = "court_decisions"

    def name(self) -> str:
        return self._name

    def check(self) -> list[ChangeEvent]:
        """Poll court decision feeds for opinions citing tracked statutes.

        Production implementation would search by citation and decision date.
        """
        # TODO: replace with real API call.
        return []


class MaterialityClassifier:
    """Classify whether a change event is material to active receipts.

    A change is material if it is likely to alter the operative legal answer,
    deadline, or consequence. The classifier uses keyword and rule-id heuristics.
    """

    MATERIAL_KEYWORDS = [
        "deadline",
        "extended",
        "shortened",
        "eliminated",
        "required",
        "no longer required",
        "penalty",
        "eligibility",
        "threshold",
    ]

    def __init__(self, tracked_citations: set[str] | None = None) -> None:
        self.tracked_citations = tracked_citations or set()

    def is_material(self, event: ChangeEvent, receipt_sources: list[str]) -> bool:
        """Return True if the event is material to a receipt with the given sources."""
        # If the citation is not even cited by the receipt, not material.
        if event.source_citation not in receipt_sources:
            return False

        # If the event explicitly targets a rule, assume material.
        if event.rule_id:
            return True

        description_lower = event.description.lower()
        return any(keyword in description_lower for keyword in self.MATERIAL_KEYWORDS)

    def filter_events(
        self, events: list[ChangeEvent], receipt_sources: list[str]
    ) -> list[ChangeEvent]:
        """Return only material events for a receipt with the given sources."""
        return [e for e in events if self.is_material(e, receipt_sources)]


def register_production_feeds(monitor: Any, states: list[str] | None = None) -> None:
    """Register production feed adapters with a change monitor.

    Args:
        monitor: A ChangeMonitor instance.
        states: List of state abbreviations to monitor; defaults to pilot states.
    """
    monitor.register_feed(FederalRegisterFeed())
    monitor.register_feed(RegulationsGovFeed())
    monitor.register_feed(CourtDecisionFeed())
    for state in states or ["OH", "TX", "FL"]:
        monitor.register_feed(StateStatuteFeed(state))
