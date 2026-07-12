"""Admin endpoints for the agency rule engine editor."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from fairnotice import EditableRule, get_default_repository
from fairnotice.catalog import get_ruleset
from fairnotice.editable_rule import RuleStatus
from fairnotice.models import FactPattern
from fairnotice.rule_repository import RuleRepository
from fairnotice.ruleset_builder import validate_ruleset

from .auth import require_api_key
from .rate_limit import check_rate_limit

router = APIRouter(prefix="/admin/rules", tags=["rule-editor"])


def _admin_key(api_key: str = Depends(require_api_key)) -> str:
    """Admin endpoints require a valid key and are rate limited."""
    check_rate_limit(api_key)
    return api_key


def _repo() -> RuleRepository:
    return get_default_repository()


@router.get("", response_model=list[dict[str, Any]])
def list_rules(repo: RuleRepository = Depends(_repo), _api_key: str = Depends(_admin_key)):
    """List the latest version of every editable rule."""
    return [r.model_dump() for r in repo.list_rules()]


@router.get("/{rule_id}", response_model=dict[str, Any])
def get_rule(rule_id: str, repo: RuleRepository = Depends(_repo), _api_key: str = Depends(_admin_key)):
    """Get the latest version of a rule."""
    rule = repo.get_rule(rule_id)
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    return rule.model_dump()


@router.get("/review/low-confidence", response_model=list[dict[str, Any]])
def list_low_confidence_rules(
    threshold: float = 0.95,
    repo: RuleRepository = Depends(_repo),
    _api_key: str = Depends(_admin_key),
):
    """List published rules with confidence below the threshold for human review."""
    rules = repo.list_rules()
    flagged = [r for r in rules if r.status == RuleStatus.PUBLISHED and r.confidence < threshold]
    return [r.model_dump() for r in sorted(flagged, key=lambda r: r.confidence)]


@router.get("/review/pilot-feedback", response_model=dict[str, Any])
def pilot_feedback_review(
    days: int = 30,
    _api_key: str = Depends(_admin_key),
):
    """Summarize pilot feedback from the last N days.

    This is intended for the 30-day pilot review and surfaces top themes,
    satisfaction trends, and comprehension indicators without PII.
    """
    from .analytics import _feedback

    cutoff = datetime.now(timezone.utc).timestamp() - days * 24 * 3600
    recent = [
        fb for fb in _feedback
        if datetime.fromisoformat(fb["submitted_at"]).timestamp() >= cutoff
    ]

    total = len(recent)
    if total == 0:
        return {
            "period_days": days,
            "total_feedback": 0,
            "summary": "No feedback received in this period.",
        }

    ratings = [fb["rating"] for fb in recent if fb.get("rating") is not None]
    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
    understood_yes = sum(1 for fb in recent if fb.get("understood_next_steps") is True)
    understood_no = sum(1 for fb in recent if fb.get("understood_next_steps") is False)
    useful_yes = sum(1 for fb in recent if fb.get("found_receipt_useful") is True)
    useful_no = sum(1 for fb in recent if fb.get("found_receipt_useful") is False)

    confusion: dict[str, int] = {}
    for fb in recent:
        area = fb.get("confusion_area") or "general"
        confusion[area] = confusion.get(area, 0) + 1

    return {
        "period_days": days,
        "total_feedback": total,
        "average_rating": avg_rating,
        "comprehension": {
            "understood_yes": understood_yes,
            "understood_no": understood_no,
        },
        "usefulness": {
            "useful_yes": useful_yes,
            "useful_no": useful_no,
        },
        "top_confusion_areas": sorted(
            confusion.items(), key=lambda x: x[1], reverse=True
        )[:5],
        "summary": (
            f"{total} feedback submissions; avg rating {avg_rating or 'N/A'}/5. "
            f"Top confusion: {max(confusion, key=confusion.get) if confusion else 'none'}."
        ),
    }


@router.get("/{rule_id}/versions", response_model=dict[str, Any])
def get_rule_versions(
    rule_id: str,
    repo: RuleRepository = Depends(_repo),
    _api_key: str = Depends(_admin_key),
):
    """Return version history for a rule."""
    history = repo.get_history(rule_id)
    if not history:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    return {
        "rule_id": rule_id,
        "versions": [r.model_dump() for r in history],
    }


@router.post("", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_rule(
    data: dict[str, Any],
    repo: RuleRepository = Depends(_repo),
    _api_key: str = Depends(_admin_key),
):
    """Create a new editable rule."""
    rule = EditableRule(**data)
    if rule.status != RuleStatus.DRAFT:
        rule.status = RuleStatus.DRAFT
    repo.save(rule)
    return rule.model_dump()


@router.post("/{rule_id}/draft", response_model=dict[str, Any])
def create_draft(
    rule_id: str,
    maintainer: str,
    repo: RuleRepository = Depends(_repo),
    _api_key: str = Depends(_admin_key),
):
    """Create a new draft version of an existing rule."""
    base = repo.get_rule(rule_id)
    if base is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    draft = repo.create_draft(base, maintainer)
    return draft.model_dump()


@router.post("/{rule_id}/submit", response_model=dict[str, Any])
def submit_for_approval(
    rule_id: str,
    repo: RuleRepository = Depends(_repo),
    _api_key: str = Depends(_admin_key),
):
    """Move a draft rule to pending approval status."""
    rule = repo.submit_for_approval(rule_id)
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rule not found or not in draft status",
        )
    return rule.model_dump()


@router.post("/{rule_id}/approve", response_model=dict[str, Any])
def approve_rule(
    rule_id: str,
    approver: str,
    notes: str = "",
    repo: RuleRepository = Depends(_repo),
    _api_key: str = Depends(_admin_key),
):
    """Approve a pending rule and publish it."""
    rule = repo.approve(rule_id, approver, notes)
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rule not found or not in pending status",
        )
    return rule.model_dump()


@router.post("/{rule_id}/archive", response_model=dict[str, Any])
def archive_rule(
    rule_id: str,
    repo: RuleRepository = Depends(_repo),
    _api_key: str = Depends(_admin_key),
):
    """Archive a rule."""
    rule = repo.archive(rule_id)
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    return rule.model_dump()


@router.post("/rulesets/validate", response_model=dict[str, Any])
def validate_ruleset_endpoint(
    data: dict[str, Any],
    _api_key: str = Depends(_admin_key),
):
    """Validate a jurisdiction + life-event ruleset against sample facts.

    This endpoint supports the multi-state ruleset packaging workflow by
    returning rule coverage, authority-status distribution, low-confidence
    rules, and a sample receipt evaluation.
    """
    jurisdiction = data.get("jurisdiction")
    life_event = data.get("life_event")
    sample_facts = data.get("sample_facts")

    if not jurisdiction or not life_event:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="jurisdiction and life_event are required",
        )

    try:
        ruleset = get_ruleset(jurisdiction, life_event)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    facts = None
    if sample_facts:
        try:
            facts = FactPattern(**sample_facts)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid sample_facts: {exc}",
            ) from exc

    return validate_ruleset(ruleset, facts)
