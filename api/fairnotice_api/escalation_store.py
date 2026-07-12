"""In-memory store for human escalation cases."""

from __future__ import annotations

from fairnotice_api.escalation import EscalationCase

_cases: dict[str, EscalationCase] = {}


def save_case(case: EscalationCase) -> None:
    """Persist an escalation case."""
    _cases[case.case_id] = case


def get_case(case_id: str) -> EscalationCase | None:
    """Retrieve a case by ID."""
    return _cases.get(case_id)


def list_open_cases() -> list[EscalationCase]:
    """Return all cases that are not resolved, newest first."""
    return [
        case
        for case in sorted(_cases.values(), key=lambda c: c.created_at, reverse=True)
        if case.status != "resolved"
    ]


def list_all_cases() -> list[EscalationCase]:
    """Return every case, newest first."""
    return sorted(_cases.values(), key=lambda c: c.created_at, reverse=True)


def reset_cases() -> None:
    """Clear all cases — intended for tests."""
    _cases.clear()
