"""In-memory store for change notifications."""

from __future__ import annotations

from fairnotice_api.change_notification import UserNotification

_notifications: dict[str, UserNotification] = {}


def save_notification(notification: UserNotification) -> None:
    """Persist a notification."""
    _notifications[notification.notification_id] = notification


def get_notification(notification_id: str) -> UserNotification | None:
    """Retrieve a single notification."""
    return _notifications.get(notification_id)


def list_notifications(receipt_id: str | None = None) -> list[UserNotification]:
    """Return notifications, optionally filtered by receipt."""
    items = sorted(
        _notifications.values(), key=lambda n: n.created_at, reverse=True
    )
    if receipt_id:
        items = [n for n in items if n.receipt_id == receipt_id]
    return items


def reset_notifications() -> None:
    """Clear all notifications — intended for tests."""
    _notifications.clear()
