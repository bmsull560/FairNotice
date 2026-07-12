"""Human escalation service for FairNotice."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from fairnotice import Receipt

from .auth import require_api_key
from .rate_limit import check_rate_limit
from .store import get_receipt

router = APIRouter(prefix="/escalations", tags=["escalation"])


def record_analytics_event(
    event_type: str,
    *,
    jurisdiction: str | None = None,
    life_event: str | None = None,
    category: str | None = None,
) -> None:
    """Record an analytics event if analytics module is available."""
    try:
        from .analytics import record_event, EventType

        record_event(
            EventType(event_type),
            jurisdiction=jurisdiction,
            life_event=life_event,
            category=category,
        )
    except Exception:
        # Analytics failures must not break the escalation flow.
        pass


class EscalationCategory(str, Enum):
    """Triage category for an escalation case."""

    FACTUAL = "factual"
    LEGAL = "legal"
    SYSTEM_LIMITATION = "system_limitation"
    EMERGENCY = "emergency"


class EscalationPriority(str, Enum):
    """Priority drives SLA target."""

    NORMAL = "normal"
    URGENT = "urgent"


class EscalationStatus(str, Enum):
    """Lifecycle status of a case."""

    OPEN = "open"
    CLAIMED = "claimed"
    RESOLVED = "resolved"


class EscalationNote(BaseModel):
    """A case note added by a navigator or the system."""

    author: str
    text: str
    created_at: datetime


class EscalationCase(BaseModel):
    """A citizen request for human review of a Fair Notice Receipt."""

    case_id: str
    receipt_id: str
    user_consent: bool
    category: EscalationCategory
    priority: EscalationPriority
    status: EscalationStatus = EscalationStatus.OPEN
    reason: str | None = None
    created_at: datetime
    sla_target: datetime
    claimed_at: datetime | None = None
    claimed_by: str | None = None
    resolved_at: datetime | None = None
    resolution: str | None = None
    updated_receipt_id: str | None = None
    notes: list[EscalationNote] = Field(default_factory=list)

    def model_dump(self, **kwargs: Any) -> dict[str, Any]:
        data = super().model_dump(**kwargs)
        data["category"] = self.category.value
        data["priority"] = self.priority.value
        data["status"] = self.status.value
        return data


class CreateEscalationRequest(BaseModel):
    """Request body to create a new escalation case."""

    receipt_id: str
    reason: str = ""
    user_consent: bool = False


class ClaimRequest(BaseModel):
    """Request body to claim a case."""

    navigator_id: str


class NoteRequest(BaseModel):
    """Request body to add a case note."""

    author: str
    text: str


class ResolveRequest(BaseModel):
    """Request body to resolve a case."""

    resolution: str
    updated_receipt_id: str | None = None


def _rate_limited(api_key: str = Depends(require_api_key)) -> str:
    """Combined dependency: valid API key + rate limit check."""
    check_rate_limit(api_key)
    return api_key


def _triage(receipt: Receipt, reason: str) -> tuple[EscalationCategory, EscalationPriority]:
    """Classify an escalation based on receipt facts and free-text reason."""
    facts = receipt.facts_assumed or {}
    reason_lower = reason.lower()

    if (
        facts.get("domestic_violence_flag")
        or facts.get("disability_flag")
        or "emergency" in reason_lower
        or "unsafe" in reason_lower
    ):
        return EscalationCategory.EMERGENCY, EscalationPriority.URGENT

    if "wrong" in reason_lower or "disagree" in reason_lower or "legal" in reason_lower:
        return EscalationCategory.LEGAL, EscalationPriority.NORMAL

    if "fact" in reason_lower or "information" in reason_lower or "mistake" in reason_lower or "change" in reason_lower or "correct" in reason_lower:
        return EscalationCategory.FACTUAL, EscalationPriority.NORMAL

    return EscalationCategory.SYSTEM_LIMITATION, EscalationPriority.NORMAL


def _sla_target(priority: EscalationPriority, now: datetime) -> datetime:
    """Return the SLA deadline from now.

    Urgent cases target 15 minutes; normal cases target 2 hours.
    The pilot treats this as continuous (business-hours refinement is future work).
    """
    minutes = 15 if priority == EscalationPriority.URGENT else 120
    return now + timedelta(minutes=minutes)


def _generate_case_id(now: datetime) -> str:
    """Generate a short case identifier."""
    return f"esc-{now.year}-{now.strftime('%Y%m%d%H%M%S')}-{now.microsecond:06d}"


@router.post("", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_escalation(
    request: CreateEscalationRequest,
    _api_key: str = Depends(_rate_limited),
):
    """Create a new escalation case from a Fair Notice Receipt."""
    receipt = get_receipt(request.receipt_id)
    if receipt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt not found",
        )

    if not request.user_consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User consent is required to share receipt context",
        )

    now = datetime.now(timezone.utc)
    category, priority = _triage(receipt, request.reason or "")
    case = EscalationCase(
        case_id=_generate_case_id(now),
        receipt_id=request.receipt_id,
        user_consent=True,
        category=category,
        priority=priority,
        reason=request.reason or None,
        created_at=now,
        sla_target=_sla_target(priority, now),
    )

    # Import store here to avoid circular imports at module load time.
    from . import escalation_store

    escalation_store.save_case(case)
    record_analytics_event(
        "escalation_created",
        jurisdiction=receipt.jurisdiction,
        life_event=receipt.life_event,
        category=category.value,
    )
    return case.model_dump()


@router.get("", response_model=list[dict[str, Any]])
def list_escalations(_api_key: str = Depends(_rate_limited)):
    """List open escalation cases for the navigator queue."""
    from . import escalation_store

    return [case.model_dump() for case in escalation_store.list_open_cases()]


@router.get("/all", response_model=list[dict[str, Any]])
def list_all_escalations(_api_key: str = Depends(_rate_limited)):
    """List every escalation case (for audit dashboards)."""
    from . import escalation_store

    return [case.model_dump() for case in escalation_store.list_all_cases()]


@router.get("/{case_id}", response_model=dict[str, Any])
def get_escalation(case_id: str, _api_key: str = Depends(_rate_limited)):
    """Retrieve a single escalation case."""
    from . import escalation_store

    case = escalation_store.get_case(case_id)
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Case not found",
        )
    return case.model_dump()


@router.post("/{case_id}/claim", response_model=dict[str, Any])
def claim_escalation(
    case_id: str,
    request: ClaimRequest,
    _api_key: str = Depends(_rate_limited),
):
    """Claim an open case for a navigator."""
    from . import escalation_store

    case = escalation_store.get_case(case_id)
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Case not found",
        )
    if case.status != EscalationStatus.OPEN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Case is not available to claim",
        )

    case.status = EscalationStatus.CLAIMED
    case.claimed_by = request.navigator_id
    case.claimed_at = datetime.now(timezone.utc)
    escalation_store.save_case(case)
    return case.model_dump()


@router.post("/{case_id}/notes", response_model=dict[str, Any])
def add_escalation_note(
    case_id: str,
    request: NoteRequest,
    _api_key: str = Depends(_rate_limited),
):
    """Append a note to a case."""
    from . import escalation_store

    case = escalation_store.get_case(case_id)
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Case not found",
        )

    note = EscalationNote(
        author=request.author,
        text=request.text,
        created_at=datetime.now(timezone.utc),
    )
    case.notes.append(note)
    escalation_store.save_case(case)
    return case.model_dump()


@router.post("/{case_id}/resolve", response_model=dict[str, Any])
def resolve_escalation(
    case_id: str,
    request: ResolveRequest,
    _api_key: str = Depends(_rate_limited),
):
    """Resolve a case, optionally linking to an updated receipt."""
    from . import escalation_store

    case = escalation_store.get_case(case_id)
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Case not found",
        )
    if case.status == EscalationStatus.RESOLVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Case is already resolved",
        )

    if request.updated_receipt_id:
        updated_receipt = get_receipt(request.updated_receipt_id)
        if updated_receipt is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Updated receipt not found",
            )

    now = datetime.now(timezone.utc)
    case.status = EscalationStatus.RESOLVED
    case.resolved_at = now
    case.resolution = request.resolution
    case.updated_receipt_id = request.updated_receipt_id
    escalation_store.save_case(case)
    return case.model_dump()
