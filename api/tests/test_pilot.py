"""Tests for pilot onboarding, webhooks, and enrollment endpoints."""

from fastapi.testclient import TestClient

from fairnotice_api.main import app
from fairnotice_api.pilot import reset_pilot_data
from fairnotice_api.rate_limit import reset_buckets

client = TestClient(app)

API_KEY = "dev-key-1"


def _headers():
    return {"X-API-Key": API_KEY}


def setup_function():
    reset_pilot_data()
    reset_buckets()


def test_set_and_get_pilot_config():
    config = {
        "state_code": "OH",
        "state_name": "Ohio",
        "primary_life_event": "involuntary_job_loss",
        "supported_languages": ["en", "es"],
        "branding": {"primary_color": "#2B6CB0"},
        "navigator_contact": {"phone": "1-800-HELP"},
        "agency_integrations": {"eligibility_api": "https://example.com/api"},
        "consent_text": "I agree to participate in the Ohio FairNotice pilot.",
        "enabled": True,
    }
    response = client.put("/pilot/config/OH", json=config, headers=_headers())
    assert response.status_code == 200, response.text

    response = client.get("/pilot/config/OH", headers=_headers())
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["state_name"] == "Ohio"
    assert data["consent_text"].startswith("I agree")


def test_pilot_config_state_code_mismatch():
    config = {
        "state_code": "TX",
        "state_name": "Texas",
        "primary_life_event": "hiring_first_employee",
        "supported_languages": ["en"],
        "branding": {},
        "navigator_contact": {},
        "agency_integrations": {},
        "enabled": True,
    }
    response = client.put("/pilot/config/OH", json=config, headers=_headers())
    assert response.status_code == 400


def test_receive_webhook():
    response = client.post(
        "/pilot/webhooks/odjfs?event_type=eligibility_update",
        json={"case_id": "123", "status": "eligible"},
        headers=_headers(),
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["received"] is True

    list_response = client.get("/pilot/webhooks?agency_system=odjfs", headers=_headers())
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1


def test_enroll_requires_consent():
    response = client.post(
        "/pilot/enroll",
        json={
            "user_id": "user-1",
            "consent_given": False,
            "consent_version": "OH-v1",
        },
        headers=_headers(),
    )
    assert response.status_code == 400


def test_enroll_user():
    response = client.post(
        "/pilot/enroll",
        json={
            "user_id": "user-1",
            "consent_given": True,
            "consent_version": "OH-v1",
            "demographics": {"language_preference": "es"},
        },
        headers=_headers(),
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["enrolled"] is True


def test_toolkit():
    response = client.get("/pilot/toolkit", headers=_headers())
    assert response.status_code == 200, response.text
    data = response.json()
    assert "checklist" in data
    assert "configurable_fields" in data
    assert any("rule editor" in item.lower() for item in data["checklist"])
