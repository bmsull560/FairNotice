"""Pilot state onboarding and configuration toolkit for FairNotice."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from .auth import require_api_key
from .rate_limit import check_rate_limit

router = APIRouter(prefix="/pilot", tags=["pilot"])


class PilotConfig(BaseModel):
    """Configuration for a pilot state instance."""

    state_code: str
    state_name: str
    primary_life_event: str
    supported_languages: list[str] = Field(default_factory=lambda: ["en", "es"])
    branding: dict[str, str | None] = Field(default_factory=dict)
    navigator_contact: dict[str, str] = Field(default_factory=dict)
    agency_integrations: dict[str, str] = Field(default_factory=dict)
    consent_text: str | None = None
    enabled: bool = True


class WebhookPayload(BaseModel):
    """Inbound event from a state agency system."""

    agency_system: str
    event_type: str
    payload: dict[str, Any]
    received_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class EnrollmentRequest(BaseModel):
    """Citizen enrollment request for the pilot."""

    user_id: str
    consent_given: bool
    consent_version: str
    demographics: dict[str, str | None] = Field(default_factory=dict)


_pilot_configs: dict[str, PilotConfig] = {}
_webhooks: list[WebhookPayload] = []
_enrollments: dict[str, EnrollmentRequest] = {}


def _rate_limited(api_key: str = Depends(require_api_key)) -> str:
    check_rate_limit(api_key)
    return api_key


@router.put("/config/{state_code}", response_model=dict[str, Any])
def set_pilot_config(
    state_code: str,
    config: PilotConfig,
    _api_key: str = Depends(_rate_limited),
):
    """Create or update a pilot state's configuration."""
    if state_code.upper() != config.state_code.upper():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="state_code in path must match config.state_code",
        )
    _pilot_configs[state_code.upper()] = config
    return {"state_code": state_code.upper(), "config": config.model_dump()}


@router.get("/config/{state_code}", response_model=dict[str, Any])
def get_pilot_config(
    state_code: str,
    _api_key: str = Depends(_rate_limited),
):
    """Retrieve a pilot state's configuration."""
    config = _pilot_configs.get(state_code.upper())
    if config is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pilot config not found",
        )
    return config.model_dump()


@router.post("/webhooks/{agency_system}", response_model=dict[str, Any])
def receive_webhook(
    agency_system: str,
    payload: dict[str, Any],
    event_type: str = "unknown",
    _api_key: str = Depends(_rate_limited),
):
    """Receive an inbound event from a state agency system."""
    entry = WebhookPayload(
        agency_system=agency_system,
        event_type=event_type,
        payload=payload,
    )
    _webhooks.append(entry)
    return {
        "received": True,
        "webhook_id": f"wh-{len(_webhooks)}",
        "agency_system": agency_system,
        "event_type": event_type,
    }


@router.get("/webhooks", response_model=list[dict[str, Any]])
def list_webhooks(
    agency_system: str | None = None,
    _api_key: str = Depends(_rate_limited),
):
    """List received agency webhooks, optionally filtered by system."""
    items = _webhooks
    if agency_system:
        items = [w for w in items if w.agency_system == agency_system]
    return [w.model_dump() for w in items]


@router.post("/enroll", response_model=dict[str, Any])
def enroll_user(
    request: EnrollmentRequest,
    _api_key: str = Depends(_rate_limited),
):
    """Record a citizen's pilot enrollment and consent."""
    if not request.consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Consent is required to enroll in the pilot",
        )
    _enrollments[request.user_id] = request
    return {
        "enrolled": True,
        "user_id": request.user_id,
        "consent_version": request.consent_version,
        "enrolled_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/enrollments", response_model=list[dict[str, Any]])
def list_enrollments(_api_key: str = Depends(_rate_limited)):
    """List all pilot enrollments (anonymized summary)."""
    return [
        {
            "user_id": e.user_id,
            "consent_version": e.consent_version,
            "enrolled_at": _enrollments[e.user_id].received_at.isoformat()
            if hasattr(_enrollments[e.user_id], "received_at")
            else None,
        }
        for e in _enrollments.values()
    ]


@router.get("/toolkit", response_model=dict[str, Any])
def onboarding_toolkit(_api_key: str = Depends(_rate_limited)):
    """Return the standard pilot onboarding checklist."""
    return {
        "checklist": [
            "Upload state-specific rules and sources via the rule editor.",
            "Configure supported languages and branding.",
            "Provide navigator contact information and escalation routing.",
            "Register agency system webhooks for eligibility and case updates.",
            "Review and publish pilot consent language.",
            "Train navigator staff on triage categories and SLA targets.",
            "Complete load testing at expected pilot volume.",
            "Sign data-sharing agreement and security addendum.",
        ],
        "configurable_fields": [
            "state_code",
            "state_name",
            "primary_life_event",
            "supported_languages",
            "branding.logo_url",
            "branding.primary_color",
            "navigator_contact.phone",
            "navigator_contact.email",
            "agency_integrations.eligibility_api",
            "agency_integrations.case_webhook_url",
            "consent_text",
        ],
    }


def reset_pilot_data() -> None:
    """Clear all pilot configuration and enrollment data — intended for tests."""
    _pilot_configs.clear()
    _webhooks.clear()
    _enrollments.clear()
