"""Change notification service for FairNotice."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from fairnotice.change_monitor import ChangeEvent, get_default_monitor

from .auth import require_api_key
from .notification_delivery import DeliveryChannel, get_delivery_service
from .rate_limit import check_rate_limit
from .store import get_receipt, list_receipts

router = APIRouter(prefix="/changes", tags=["change-notification"])


def record_analytics_event(
    event_type: str,
    *,
    count: int = 1,
) -> None:
    """Record an analytics event if analytics module is available."""
    try:
        from .analytics import record_event, EventType

        record_event(EventType(event_type), detail=f"count={count}")
    except Exception:
        pass


class UserNotification(BaseModel):
    """A notification to a citizen about a change affecting their receipt."""

    notification_id: str
    receipt_id: str
    event_id: str
    type: str = "source_changed"
    title: str
    message: str
    correction_deadline: datetime
    status: str = "unread"  # unread, read, acknowledged
    created_at: datetime
    old_answer_summary: str
    new_answer_summary: str | None = None

    def model_dump(self, **kwargs: Any) -> dict[str, Any]:
        data = super().model_dump(**kwargs)
        return data


class SimulateChangeRequest(BaseModel):
    """Request body to simulate a source change."""

    description: str
    rule_id: str | None = None
    old_version: str | None = None
    new_version: str | None = None
    change_type: str = "amendment"


class ApplyChangesResponse(BaseModel):
    """Summary of a change-application run."""

    events_applied: int
    notifications_created: int
    affected_receipt_ids: list[str]


def _rate_limited(api_key: str = Depends(require_api_key)) -> str:
    """Combined dependency: valid API key + rate limit check."""
    check_rate_limit(api_key)
    return api_key


def _generate_event_id(citation: str, now: datetime) -> str:
    """Create a short event identifier."""
    safe_citation = citation.replace(" ", "_").replace("/", "-")[:30]
    return f"evt-{safe_citation}-{now.strftime('%Y%m%d%H%M%S')}-{now.microsecond:06d}"


def _generate_notification_id(now: datetime) -> str:
    """Create a short notification identifier."""
    return f"ntf-{now.year}-{now.strftime('%Y%m%d%H%M%S')}-{now.microsecond:06d}"


@router.post("/simulate", response_model=dict[str, Any])
def simulate_change(
    citation: str,
    request: SimulateChangeRequest,
    _api_key: str = Depends(_rate_limited),
):
    """Simulate a change to a legal source (for testing and demos)."""
    monitor = get_default_monitor()
    now = datetime.now(timezone.utc)
    event = ChangeEvent(
        event_id=_generate_event_id(citation, now),
        source_citation=citation,
        rule_id=request.rule_id,
        old_version=request.old_version,
        new_version=request.new_version,
        change_type=request.change_type,
        description=request.description,
        detected_at=now,
    )
    monitor.simulate(event)
    return event.model_dump()


@router.post("/check", response_model=list[dict[str, Any]])
def check_changes(_api_key: str = Depends(_rate_limited)):
    """Poll all registered source feeds and return newly detected events."""
    monitor = get_default_monitor()
    events = monitor.check_all()
    return [event.model_dump() for event in events]


@router.get("/pending", response_model=list[dict[str, Any]])
def list_pending_changes(_api_key: str = Depends(_rate_limited)):
    """List change events that have not yet been applied."""
    monitor = get_default_monitor()
    return [event.model_dump() for event in monitor.pending_events()]


@router.get("", response_model=list[dict[str, Any]])
def list_applied_changes(_api_key: str = Depends(_rate_limited)):
    """Return the audit log of applied source changes."""
    monitor = get_default_monitor()
    return [event.model_dump() for event in monitor.applied_events()]


@router.post("/apply", response_model=ApplyChangesResponse)
def apply_changes(_api_key: str = Depends(_rate_limited)):
    """Apply pending source changes and notify affected receipt holders."""
    from . import notification_store

    monitor = get_default_monitor()
    pending = monitor.pending_events()

    events_applied = 0
    notifications_created = 0
    affected_receipt_ids: set[str] = set()
    now = datetime.now(timezone.utc)
    correction_deadline = now + timedelta(days=30)

    for event in pending:
        affected = _affected_receipts(event.source_citation)
        for receipt in affected:
            notification = UserNotification(
                notification_id=_generate_notification_id(now),
                receipt_id=receipt.receipt_id,
                event_id=event.event_id,
                type="source_changed",
                title=f"A law affecting your Fair Notice Receipt has changed",
                message=(
                    f"{event.description} This change may affect the answer for "
                    f"{event.source_citation}. A 30-day correction period applies."
                ),
                correction_deadline=correction_deadline,
                status="unread",
                created_at=now,
                old_answer_summary=receipt.elements.answer[:200],
                new_answer_summary=None,
            )
            notification_store.save_notification(notification)
            notifications_created += 1
            affected_receipt_ids.add(receipt.receipt_id)

        monitor.mark_applied(event.event_id)
        events_applied += 1

    record_analytics_event("notification_delivered", count=notifications_created)
    return ApplyChangesResponse(
        events_applied=events_applied,
        notifications_created=notifications_created,
        affected_receipt_ids=sorted(affected_receipt_ids),
    )


@router.get("/notifications", response_model=list[dict[str, Any]])
def list_notifications(
    receipt_id: str | None = Query(None),
    _api_key: str = Depends(_rate_limited),
):
    """List user notifications, optionally filtered by receipt."""
    from . import notification_store

    return [
        notification.model_dump()
        for notification in notification_store.list_notifications(receipt_id)
    ]


@router.post("/notifications/{notification_id}/acknowledge", response_model=dict[str, Any])
def acknowledge_notification(
    notification_id: str,
    _api_key: str = Depends(_rate_limited),
):
    """Mark a notification as acknowledged by the user."""
    from . import notification_store

    notification = notification_store.get_notification(notification_id)
    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )
    notification.status = "acknowledged"
    notification_store.save_notification(notification)
    record_analytics_event("notification_acknowledged")
    return notification.model_dump()


def _affected_receipts(source_citation: str) -> list[Any]:
    """Return all saved receipts that cite the given source."""
    matched = []
    for receipt in list_receipts():
        for source in receipt.elements.sources:
            if source.citation == source_citation:
                matched.append(receipt)
                break
    return matched


@router.get("/receipts/{receipt_id}/affected-by", response_model=list[dict[str, Any]])
def receipt_affected_by(
    receipt_id: str,
    _api_key: str = Depends(_rate_limited),
):
    """Return applied change events that affected a specific receipt."""
    from . import notification_store

    notifications = notification_store.list_notifications(receipt_id=receipt_id)
    monitor = get_default_monitor()
    applied = {event.event_id: event for event in monitor.applied_events()}
    return [
        applied[n.event_id].model_dump()
        for n in notifications
        if n.event_id in applied
    ]


@router.post("/notifications/{notification_id}/deliver", response_model=dict[str, Any])
def deliver_notification(
    notification_id: str,
    channels: list[str] | None = None,
    recipient: str = "user@example.com",
    _api_key: str = Depends(_rate_limited),
):
    """Deliver a notification through the requested channels.

    If no channels are provided, uses all enabled channels.
    """
    service = get_delivery_service()
    delivery_channels = None
    if channels:
        delivery_channels = [DeliveryChannel(c) for c in channels]
    attempts = service.deliver(notification_id, recipient, delivery_channels)
    return {
        "notification_id": notification_id,
        "attempts": [
            {
                "attempt_id": a.attempt_id,
                "channel": a.channel.value,
                "recipient": a.recipient,
                "status": a.status.value,
                "attempted_at": a.attempted_at.isoformat(),
            }
            for a in attempts
        ],
    }


@router.get("/delivery/channels", response_model=dict[str, Any])
def list_delivery_channels(_api_key: str = Depends(_rate_limited)):
    """Return configured notification delivery channels."""
    service = get_delivery_service()
    return service.summary()


@router.post("/delivery/channels/{channel}/enable", response_model=dict[str, Any])
def enable_delivery_channel(
    channel: str,
    _api_key: str = Depends(_rate_limited),
):
    """Enable a delivery channel (email, sms, push)."""
    service = get_delivery_service()
    service.enable_channel(DeliveryChannel(channel))
    return service.summary()


@router.post("/delivery/channels/{channel}/disable", response_model=dict[str, Any])
def disable_delivery_channel(
    channel: str,
    _api_key: str = Depends(_rate_limited),
):
    """Disable a delivery channel."""
    service = get_delivery_service()
    service.disable_channel(DeliveryChannel(channel))
    return service.summary()
