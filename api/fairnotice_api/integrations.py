"""Third-party integrator features: webhooks, sandbox data, and API key management.

These endpoints support the Open Legal-Answer Architecture by letting external
civic apps, legal aid tools, and HR platforms subscribe to changes and test
against synthetic data.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, HttpUrl

from .auth import require_api_key
from .config import API_KEYS
from .rate_limit import check_rate_limit

router = APIRouter(prefix="/integrations", tags=["integrations"])


class WebhookEvent(str, Enum):
    """Events that integrators can subscribe to."""

    RECEIPT_GENERATED = "receipt.generated"
    RULE_CHANGED = "rule.changed"
    CORRECTION_LOGGED = "correction.logged"


class WebhookSubscription(BaseModel):
    """A third-party webhook subscription."""

    subscription_id: str
    url: HttpUrl
    events: list[WebhookEvent]
    api_key: str
    created_at: datetime
    active: bool = True


class CreateSubscriptionRequest(BaseModel):
    """Request body to create a webhook subscription."""

    url: HttpUrl
    events: list[WebhookEvent] = Field(default_factory=list)


class RotateKeyRequest(BaseModel):
    """Request body to rotate an API key."""

    name: str = Field(..., description="Human-readable name for the new key")


_webhook_subscriptions: dict[str, WebhookSubscription] = {}


def reset_integrations() -> None:
    """Clear all integration state — intended for tests."""
    _webhook_subscriptions.clear()


def _rate_limited(api_key: str = Depends(require_api_key)) -> str:
    check_rate_limit(api_key)
    return api_key


@router.post("/webhooks", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_subscription(
    request: CreateSubscriptionRequest,
    api_key: str = Depends(_rate_limited),
):
    """Subscribe to webhook events for receipt, rule, and correction changes."""
    subscription_id = f"wh-{secrets.token_hex(8)}"
    subscription = WebhookSubscription(
        subscription_id=subscription_id,
        url=request.url,
        events=request.events or list(WebhookEvent),
        api_key=api_key,
        created_at=datetime.now(timezone.utc),
    )
    _webhook_subscriptions[subscription_id] = subscription
    return {
        "subscription_id": subscription_id,
        "url": str(subscription.url),
        "events": [e.value for e in subscription.events],
        "created_at": subscription.created_at.isoformat(),
        "active": subscription.active,
    }


@router.get("/webhooks", response_model=list[dict[str, Any]])
def list_subscriptions(api_key: str = Depends(_rate_limited)):
    """List webhook subscriptions owned by the caller's API key."""
    return [
        {
            "subscription_id": s.subscription_id,
            "url": str(s.url),
            "events": [e.value for e in s.events],
            "created_at": s.created_at.isoformat(),
            "active": s.active,
        }
        for s in _webhook_subscriptions.values()
        if s.api_key == api_key
    ]


@router.delete("/webhooks/{subscription_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subscription(
    subscription_id: str,
    api_key: str = Depends(_rate_limited),
):
    """Delete a webhook subscription."""
    subscription = _webhook_subscriptions.get(subscription_id)
    if subscription is None or subscription.api_key != api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found",
        )
    del _webhook_subscriptions[subscription_id]
    return None


def get_subscriptions_for_event(event: WebhookEvent) -> list[WebhookSubscription]:
    """Return active subscriptions interested in a given event."""
    return [
        s for s in _webhook_subscriptions.values()
        if s.active and event in s.events
    ]


@router.post("/keys/rotate", response_model=dict[str, Any])
def rotate_api_key(
    request: RotateKeyRequest,
    api_key: str = Depends(_rate_limited),
):
    """Rotate the caller's API key and return a new key.

    This is a simple in-memory rotation for demonstration. Production would
    persist keys to a database and enforce expiration.
    """
    new_key = f"fn-{secrets.token_urlsafe(32)}"
    API_KEYS.discard(api_key)
    API_KEYS.add(new_key)
    return {
        "api_key": new_key,
        "name": request.name,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "note": "Store this key securely; it will not be shown again.",
    }


@router.get("/sandbox/receipt", response_model=dict[str, Any])
def sandbox_receipt(_api_key: str = Depends(_rate_limited)):
    """Return a synthetic Fair Notice Receipt for integration testing.

    This receipt is not legally valid and is clearly marked as sandbox data.
    """
    return {
        "sandbox": True,
        "receipt_id": "fnr-sandbox-example",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "life_event": "involuntary_job_loss",
        "jurisdiction": "OH",
        "facts_assumed": {
            "separation_date": "2026-06-15",
            "employer_size": 450,
            "separation_type": "involuntary",
            "household_size": 3,
            "monthly_income": 0,
            "current_health_coverage": True,
            "has_401k": False,
            "language_preference": "en",
        },
        "elements": {
            "answer": "This is a sandbox receipt for integration testing only.",
            "next_actions": [
                {
                    "description": "Sandbox action: confirm your employer has your current address.",
                    "deadline": None,
                    "where": None,
                    "resource_url": None,
                }
            ],
            "consequences": [
                {
                    "description": "Sandbox consequence: no legal effect.",
                    "severity": "informational",
                }
            ],
            "sources": [{"citation": "Sandbox Source"}],
            "authority_status": "agency_guidance",
            "reliance_status": {
                "protected": False,
                "remedies": [],
                "conditions": [],
            },
            "human_escalation": {"available": True, "route": "live_chat"},
            "challenge_route": {"method": "online_form", "deadline": "30_days"},
            "expiration": "2026-12-31T23:59:59Z",
            "change_notification": True,
        },
    }


@router.get("/policy", response_model=dict[str, Any])
def integration_policy(_api_key: str = Depends(_rate_limited)):
    """Return the current integration policy and breaking-change contract."""
    return {
        "api_version": "v1",
        "openapi_url": "/openapi.json",
        "docs_url": "/docs",
        "breaking_change_notice_days": 90,
        "deprecation_policy": (
            "Endpoints marked deprecated will continue to function for at least "
            "90 days after the deprecation notice."
        ),
        "rate_limit": {
            "requests_per_window": 100,
            "window_seconds": 60,
        },
        "recommended_practices": [
            "Subscribe to rule.changed webhooks to stay current on legal updates.",
            "Use the sandbox receipt for automated CI tests.",
            "Rotate API keys quarterly.",
            "Handle 429 responses with exponential backoff.",
        ],
    }
