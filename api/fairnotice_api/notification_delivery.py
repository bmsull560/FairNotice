"""Notification delivery channels for change notifications.

Supports email, SMS, and push notification delivery with retry tracking.
Production implementations would call third-party gateways; this module provides
a structured interface and fallback logging.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class DeliveryChannel(str, Enum):
    """Supported notification delivery channels."""

    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"


class DeliveryStatus(str, Enum):
    """Result status of a delivery attempt."""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    DEFERRED = "deferred"


@dataclass
class DeliveryAttempt:
    """Record of a single delivery attempt."""

    attempt_id: str
    notification_id: str
    channel: DeliveryChannel
    recipient: str
    status: DeliveryStatus
    attempted_at: datetime
    provider_response: str | None = None


class NotificationDeliveryService:
    """Deliver change notifications across configured channels."""

    def __init__(self) -> None:
        self._attempts: list[DeliveryAttempt] = []
        self._channels: dict[DeliveryChannel, bool] = {
            DeliveryChannel.EMAIL: True,
            DeliveryChannel.SMS: False,
            DeliveryChannel.PUSH: False,
        }

    def enable_channel(self, channel: DeliveryChannel) -> None:
        self._channels[channel] = True

    def disable_channel(self, channel: DeliveryChannel) -> None:
        self._channels[channel] = False

    def deliver(
        self,
        notification_id: str,
        recipient: str,
        channels: list[DeliveryChannel] | None = None,
    ) -> list[DeliveryAttempt]:
        """Attempt delivery on the requested channels.

        If no channels are requested, uses all enabled channels.
        """
        if channels is None:
            channels = [c for c, enabled in self._channels.items() if enabled]

        attempts: list[DeliveryAttempt] = []
        for channel in channels:
            attempt = self._attempt_delivery(notification_id, recipient, channel)
            attempts.append(attempt)
            self._attempts.append(attempt)
        return attempts

    def _attempt_delivery(
        self, notification_id: str, recipient: str, channel: DeliveryChannel
    ) -> DeliveryAttempt:
        now = datetime.now(timezone.utc)
        if not self._channels.get(channel, False):
            return DeliveryAttempt(
                attempt_id=self._generate_attempt_id(),
                notification_id=notification_id,
                channel=channel,
                recipient=recipient,
                status=DeliveryStatus.DEFERRED,
                attempted_at=now,
                provider_response=f"{channel.value} channel not enabled",
            )

        # Production: call email/SMS/push gateway here.
        # For the pilot, simulate successful delivery.
        return DeliveryAttempt(
            attempt_id=self._generate_attempt_id(),
            notification_id=notification_id,
            channel=channel,
            recipient=recipient,
            status=DeliveryStatus.SENT,
            attempted_at=now,
            provider_response=f"Simulated {channel.value} delivery to {recipient}",
        )

    def _generate_attempt_id(self) -> str:
        now = datetime.now(timezone.utc)
        return f"att-{now.strftime('%Y%m%d%H%M%S')}-{now.microsecond:06d}"

    def attempts_for(self, notification_id: str) -> list[DeliveryAttempt]:
        return [a for a in self._attempts if a.notification_id == notification_id]

    def summary(self) -> dict[str, Any]:
        total = len(self._attempts)
        by_status: dict[str, int] = {}
        for attempt in self._attempts:
            by_status[attempt.status.value] = by_status.get(attempt.status.value, 0) + 1
        return {
            "total_attempts": total,
            "by_status": by_status,
            "channels": {c.value: enabled for c, enabled in self._channels.items()},
        }

    def reset(self) -> None:
        self._attempts.clear()


# Singleton service instance.
_delivery_service: NotificationDeliveryService | None = None


def get_delivery_service() -> NotificationDeliveryService:
    global _delivery_service
    if _delivery_service is None:
        _delivery_service = NotificationDeliveryService()
    return _delivery_service


def reset_delivery_service() -> None:
    global _delivery_service
    if _delivery_service is not None:
        _delivery_service.reset()
