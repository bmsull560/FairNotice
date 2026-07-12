"""Aggregate analytics and feedback collection for FairNotice.

All metrics are intentionally stored without PII. Event data includes counts,
categories, and timestamps — never email addresses, names, or receipt contents.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from .auth import require_api_key
from .rate_limit import check_rate_limit

router = APIRouter(prefix="/analytics", tags=["analytics"])


class EventType(str, Enum):
    """Types of anonymized analytics events."""

    RECEIPT_GENERATED = "receipt_generated"
    ESCALATION_CREATED = "escalation_created"
    SHARE_LINK_CREATED = "share_link_created"
    FEEDBACK_SUBMITTED = "feedback_submitted"
    NOTIFICATION_DELIVERED = "notification_delivered"
    NOTIFICATION_ACKNOWLEDGED = "notification_acknowledged"


class AnalyticsEvent(BaseModel):
    """A single anonymized analytics event."""

    event_id: str
    event_type: EventType
    occurred_at: datetime
    jurisdiction: str | None = None
    life_event: str | None = None
    category: str | None = None
    rating: int | None = Field(None, ge=1, le=5)
    detail: str | None = None
    variant: str | None = None  # e.g. A/B language variant


class EquityDimensions(BaseModel):
    """Optional demographic dimensions for equity disaggregation.

    All fields are optional and collected only for aggregate analytics.
    No PII is stored with these dimensions.
    """

    language_preference: str | None = None
    literacy_level: str | None = None
    disability_status: str | None = None
    income_bracket: str | None = None
    geographic_region: str | None = None
    race_ethnicity: str | None = None
    age_cohort: str | None = None
    digital_access_level: str | None = None


class FeedbackSubmission(BaseModel):
    """Structured citizen feedback tied to a receipt experience."""

    receipt_id: str
    rating: int = Field(..., ge=1, le=5)
    understood_next_steps: bool | None = None
    found_receipt_useful: bool | None = None
    confusion_area: str | None = None
    comment: str | None = None
    equity_dimensions: EquityDimensions | None = None


_events: list[AnalyticsEvent] = []
_feedback: list[dict[str, Any]] = []


def _generate_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")


def record_event(
    event_type: EventType,
    *,
    jurisdiction: str | None = None,
    life_event: str | None = None,
    category: str | None = None,
    rating: int | None = None,
    detail: str | None = None,
    variant: str | None = None,
) -> AnalyticsEvent:
    """Record an anonymized analytics event."""
    event = AnalyticsEvent(
        event_id=_generate_id(),
        event_type=event_type,
        occurred_at=datetime.now(timezone.utc),
        jurisdiction=jurisdiction,
        life_event=life_event,
        category=category,
        rating=rating,
        detail=detail,
        variant=variant,
    )
    _events.append(event)
    return event


def record_feedback(submission: FeedbackSubmission) -> dict[str, Any]:
    """Store citizen feedback without PII."""
    entry = {
        "feedback_id": _generate_id(),
        "receipt_id": submission.receipt_id,
        "rating": submission.rating,
        "understood_next_steps": submission.understood_next_steps,
        "found_receipt_useful": submission.found_receipt_useful,
        "confusion_area": submission.confusion_area,
        "comment": submission.comment,
        "equity_dimensions": (
            submission.equity_dimensions.model_dump(exclude_none=True)
            if submission.equity_dimensions
            else {}
        ),
        "submitted_at": datetime.now(timezone.utc).isoformat(),
    }
    _feedback.append(entry)
    record_event(
        EventType.FEEDBACK_SUBMITTED,
        category=submission.confusion_area or "general",
        rating=submission.rating,
        detail=f"understood={submission.understood_next_steps}",
    )
    return entry


def reset_analytics() -> None:
    """Clear all analytics data — intended for tests."""
    _events.clear()
    _feedback.clear()


def _rate_limited(api_key: str = Depends(require_api_key)) -> str:
    check_rate_limit(api_key)
    return api_key


@router.post("/events", response_model=dict[str, Any])
def submit_feedback(
    submission: FeedbackSubmission,
    _api_key: str = Depends(_rate_limited),
):
    """Submit structured citizen feedback after a receipt experience."""
    return record_feedback(submission)


def _build_metrics(
    events: list[AnalyticsEvent],
    jurisdiction: str | None,
    life_event: str | None,
    dimension: str | None = None,
) -> dict[str, Any]:
    """Build metrics dict from a list of events."""
    filtered = events
    if jurisdiction:
        filtered = [e for e in filtered if e.jurisdiction == jurisdiction]
    if life_event:
        filtered = [e for e in filtered if e.life_event == life_event]

    receipt_events = [e for e in filtered if e.event_type == EventType.RECEIPT_GENERATED]
    escalation_events = [e for e in filtered if e.event_type == EventType.ESCALATION_CREATED]
    feedback_events = [e for e in filtered if e.event_type == EventType.FEEDBACK_SUBMITTED]

    # Most-asked questions = receipt generation grouped by jurisdiction + life event.
    question_counts: dict[tuple[str | None, str | None], int] = {}
    for e in receipt_events:
        key = (e.jurisdiction, e.life_event)
        question_counts[key] = question_counts.get(key, 0) + 1

    most_asked = [
        {
            "jurisdiction": juris or "unknown",
            "life_event": event or "unknown",
            "count": count,
        }
        for (juris, event), count in sorted(
            question_counts.items(), key=lambda x: x[1], reverse=True
        )
    ]

    # Escalation rate = escalations / receipts.
    total_receipts = len(receipt_events)
    total_escalations = len(escalation_events)
    escalation_rate = (
        round(total_escalations / total_receipts, 4) if total_receipts else 0.0
    )

    # Escalation triage category breakdown.
    escalation_categories: dict[str, int] = {}
    for e in escalation_events:
        category = e.category or "unknown"
        escalation_categories[category] = escalation_categories.get(category, 0) + 1

    # Confusion patterns from feedback.
    confusion_areas: dict[str, int] = {}
    useful_yes = 0
    useful_no = 0
    understood_yes = 0
    understood_no = 0
    ratings: list[int] = []
    for e in feedback_events:
        if e.rating:
            ratings.append(e.rating)
        if e.detail and e.detail.startswith("understood="):
            value = e.detail.split("=", 1)[1]
            if value == "True":
                understood_yes += 1
            elif value == "False":
                understood_no += 1
        category = e.category or "general"
        confusion_areas[category] = confusion_areas.get(category, 0) + 1

    for fb in _feedback:
        if fb.get("found_receipt_useful") is True:
            useful_yes += 1
        elif fb.get("found_receipt_useful") is False:
            useful_no += 1

    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None

    # Equity disaggregation by requested dimension.
    equity_breakdown: dict[str, dict[str, Any]] = {}
    if dimension:
        equity_breakdown[dimension] = {}
        for fb in _feedback:
            dims = fb.get("equity_dimensions") or {}
            value = dims.get(dimension)
            bucket = value if value is not None else "not_reported"
            if bucket not in equity_breakdown[dimension]:
                equity_breakdown[dimension][bucket] = {
                    "count": 0,
                    "rating_sum": 0,
                    "understood_yes": 0,
                    "understood_no": 0,
                    "useful_yes": 0,
                    "useful_no": 0,
                }
            entry = equity_breakdown[dimension][bucket]
            entry["count"] += 1
            if fb.get("rating") is not None:
                entry["rating_sum"] += fb["rating"]
            if fb.get("understood_next_steps") is True:
                entry["understood_yes"] += 1
            elif fb.get("understood_next_steps") is False:
                entry["understood_no"] += 1
            if fb.get("found_receipt_useful") is True:
                entry["useful_yes"] += 1
            elif fb.get("found_receipt_useful") is False:
                entry["useful_no"] += 1

        # Convert rating sums to averages.
        for bucket, values in equity_breakdown[dimension].items():
            count = values["count"]
            values["average_rating"] = (
                round(values.pop("rating_sum") / count, 2) if count else None
            )

    return {
        "period": {
            "start": min(e.occurred_at for e in filtered).isoformat() if filtered else None,
            "end": max(e.occurred_at for e in filtered).isoformat() if filtered else None,
        },
        "filters": {
            "jurisdiction": jurisdiction,
            "life_event": life_event,
            "dimension": dimension,
        },
        "summary": {
            "total_receipts": total_receipts,
            "total_escalations": total_escalations,
            "total_feedback_submissions": len(_feedback),
            "escalation_rate": escalation_rate,
            "average_rating": avg_rating,
        },
        "most_asked": most_asked,
        "escalation_categories": escalation_categories,
        "confusion_patterns": confusion_areas,
        "feedback_indicators": {
            "found_receipt_useful_yes": useful_yes,
            "found_receipt_useful_no": useful_no,
            "understood_next_steps_yes": understood_yes,
            "understood_next_steps_no": understood_no,
        },
        "equity_disaggregation": equity_breakdown,
    }


@router.get("/metrics", response_model=dict[str, Any])
def get_metrics(
    jurisdiction: str | None = None,
    life_event: str | None = None,
    dimension: str | None = None,
    _api_key: str = Depends(_rate_limited),
):
    """Return aggregate metrics without PII.

    Optionally filter by jurisdiction and/or life event, and disaggregate
    feedback by an equity dimension (e.g. language_preference, age_cohort).
    """
    return _build_metrics(_events, jurisdiction, life_event, dimension)


@router.get("/reports/quarterly", response_model=dict[str, Any])
def quarterly_report(_api_key: str = Depends(_rate_limited)):
    """Return a template-friendly quarterly summary report."""
    metrics = _build_metrics(_events, None, None, None)
    return {
        "report_type": "quarterly",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "metrics": metrics,
        "narrative": {
            "top_question": metrics["most_asked"][0] if metrics["most_asked"] else None,
            "key_insight": (
                f"Escalation rate is {metrics['summary']['escalation_rate']:.1%}. "
                f"Average citizen rating is {metrics['summary']['average_rating'] or 'N/A'}/5."
            ),
            "recommended_actions": [
                "Review confusion patterns for areas with high feedback volume.",
                "Compare escalation categories against rule confidence scores.",
                "Disaggregate metrics by language, literacy, and geography in next report.",
            ],
        },
    }


@router.get("/evaluations/report", response_model=dict[str, Any])
def evaluation_report(
    pilot_id: str | None = None,
    _api_key: str = Depends(_rate_limited),
):
    """Return a pilot evaluation report with outcomes and equity analysis.

    This endpoint is intended for the Phase 1 pilot evaluation. Outcome
    metrics may combine system telemetry with manually entered state-agency
    data until external integrations are available.
    """
    base_metrics = _build_metrics(_events, None, None, None)

    # Count feedback that explicitly reports understanding next steps.
    understood_yes = base_metrics["feedback_indicators"]["understood_next_steps_yes"]
    understood_no = base_metrics["feedback_indicators"]["understood_next_steps_no"]
    understood_total = understood_yes + understood_no
    comprehension_score = (
        round(understood_yes / understood_total, 4) if understood_total else None
    )

    # Disaggregate by every supported equity dimension.
    equity_dimensions = [
        "language_preference",
        "literacy_level",
        "disability_status",
        "income_bracket",
        "geographic_region",
        "race_ethnicity",
        "age_cohort",
        "digital_access_level",
    ]
    equity_analysis = {
        dim: _build_metrics(_events, None, None, dim)["equity_disaggregation"].get(
            dim, {}
        )
        for dim in equity_dimensions
    }

    # Strip empty dimensions from the report.
    equity_analysis = {
        k: v for k, v in equity_analysis.items() if v
    }

    return {
        "report_type": "pilot_evaluation",
        "pilot_id": pilot_id or "pilot-phase-1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "participating_jurisdictions": sorted(
                {e.jurisdiction for e in _events if e.jurisdiction}
            ),
            "life_events_covered": sorted(
                {e.life_event for e in _events if e.life_event}
            ),
        },
        "outcome_metrics": {
            "missed_deadline_rate": {
                "value": None,
                "target": "<10%",
                "source": "state_agency_administrative_data",
                "note": "Requires matched control data from participating agency.",
            },
            "benefit_claim_rate": {
                "value": None,
                "target": ">90%",
                "source": "state_agency_administrative_data",
                "note": "Requires benefit-program administrative data.",
            },
            "penalty_incidence_reduction": {
                "value": None,
                "target": "measurable_reduction",
                "source": "irs_and_state_tax_agency_data",
                "note": "Requires pre/post or control-group comparison.",
            },
            "user_comprehension_score": {
                "value": comprehension_score,
                "target": ">80%",
                "source": "post_receipt_feedback",
            },
        },
        "process_metrics": {
            "total_receipts": base_metrics["summary"]["total_receipts"],
            "total_escalations": base_metrics["summary"]["total_escalations"],
            "escalation_rate": base_metrics["summary"]["escalation_rate"],
            "average_rating": base_metrics["summary"]["average_rating"],
            "most_asked": base_metrics["most_asked"],
            "confusion_patterns": base_metrics["confusion_patterns"],
        },
        "equity_analysis": equity_analysis,
        "recommendations": [
            "Compare pilot participants against matched controls for missed-deadline and benefit-claim outcomes.",
            "Review equity_analysis for dimensions where comprehension or usefulness lags.",
            "Investigate confusion patterns with highest volume for rule or intake improvements.",
            "Validate outcome metrics against agency administrative data before final Phase 1 report.",
        ],
    }


@router.get("/experiments/variants", response_model=dict[str, Any])
def variant_comparison(_api_key: str = Depends(_rate_limited)):
    """Compare comprehension and satisfaction by receipt language variant.

    Useful for A/B tests of plain vs. detailed receipt language.
    """
    variants: dict[str, dict[str, Any]] = {}

    # Build receipt counts by variant from generation events.
    for event in _events:
        if event.event_type == EventType.RECEIPT_GENERATED and event.variant:
            bucket = variants.setdefault(event.variant, {
                "receipts": 0,
                "feedback_count": 0,
                "rating_sum": 0,
                "understood_yes": 0,
                "understood_no": 0,
                "useful_yes": 0,
                "useful_no": 0,
            })
            bucket["receipts"] += 1

    # Aggregate feedback by looking up receipt variant from stored receipts.
    from .store import list_receipts
    receipt_variants = {
        r.receipt_id: r.language_variant for r in list_receipts()
    }

    for fb in _feedback:
        variant = receipt_variants.get(fb.get("receipt_id", ""), "unknown")
        bucket = variants.setdefault(variant, {
            "receipts": 0,
            "feedback_count": 0,
            "rating_sum": 0,
            "understood_yes": 0,
            "understood_no": 0,
            "useful_yes": 0,
            "useful_no": 0,
        })
        bucket["feedback_count"] += 1
        if fb.get("rating") is not None:
            bucket["rating_sum"] += fb["rating"]
        if fb.get("understood_next_steps") is True:
            bucket["understood_yes"] += 1
        elif fb.get("understood_next_steps") is False:
            bucket["understood_no"] += 1
        if fb.get("found_receipt_useful") is True:
            bucket["useful_yes"] += 1
        elif fb.get("found_receipt_useful") is False:
            bucket["useful_no"] += 1

    for bucket in variants.values():
        count = bucket["feedback_count"]
        bucket["average_rating"] = round(bucket["rating_sum"] / count, 2) if count else None
        understood_total = bucket["understood_yes"] + bucket["understood_no"]
        bucket["comprehension_rate"] = (
            round(bucket["understood_yes"] / understood_total, 4)
            if understood_total
            else None
        )
        del bucket["rating_sum"]

    return {
        "experiment": "receipt_language_variant",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "variants": variants,
    }
