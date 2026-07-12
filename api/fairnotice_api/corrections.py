"""Public correction log for FairNotice.

A correction is a material change to a published rule or receipt answer that
requires transparency under the non-negotiable product requirements.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from .auth import require_api_key
from .rate_limit import check_rate_limit

router = APIRouter(prefix="/corrections", tags=["corrections"])


class Correction(BaseModel):
    """A publicly logged correction to a rule or receipt answer."""

    correction_id: str
    rule_id: str | None
    receipt_id: str | None
    source_citation: str | None
    description: str
    original_answer_summary: str | None
    corrected_answer_summary: str | None
    affected_receipt_count: int = 0
    reported_at: datetime
    resolved_at: datetime | None = None
    resolution: str | None = None


_corrections: list[Correction] = []


def _rate_limited(api_key: str = Depends(require_api_key)) -> str:
    check_rate_limit(api_key)
    return api_key


def log_correction(
    *,
    rule_id: str | None = None,
    receipt_id: str | None = None,
    source_citation: str | None = None,
    description: str,
    original_answer_summary: str | None = None,
    corrected_answer_summary: str | None = None,
    affected_receipt_count: int = 0,
) -> Correction:
    """Record a correction in the public log."""
    correction = Correction(
        correction_id=f"corr-{len(_corrections) + 1:06d}",
        rule_id=rule_id,
        receipt_id=receipt_id,
        source_citation=source_citation,
        description=description,
        original_answer_summary=original_answer_summary,
        corrected_answer_summary=corrected_answer_summary,
        affected_receipt_count=affected_receipt_count,
        reported_at=datetime.now(timezone.utc),
    )
    _corrections.append(correction)
    return correction


def reset_corrections() -> None:
    """Clear the correction log — intended for tests."""
    _corrections.clear()


@router.get("", response_model=list[dict[str, Any]])
def list_corrections(
    rule_id: str | None = None,
    resolved: bool | None = None,
    _api_key: str = Depends(_rate_limited),
):
    """Return the public correction log, optionally filtered."""
    items = _corrections
    if rule_id:
        items = [c for c in items if c.rule_id == rule_id]
    if resolved is not None:
        items = [c for c in items if (c.resolved_at is not None) == resolved]
    return [c.model_dump() for c in sorted(items, key=lambda x: x.reported_at, reverse=True)]


@router.post("/{correction_id}/resolve", response_model=dict[str, Any])
def resolve_correction(
    correction_id: str,
    resolution: str,
    _api_key: str = Depends(_rate_limited),
):
    """Mark a correction as resolved with a public explanation."""
    for correction in _corrections:
        if correction.correction_id == correction_id:
            correction.resolved_at = datetime.now(timezone.utc)
            correction.resolution = resolution
            return correction.model_dump()
    return {"detail": "Correction not found"}
