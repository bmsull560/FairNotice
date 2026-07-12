"""Tests for the human escalation service."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from fairnotice.change_monitor import reset_default_monitor
from fairnotice.rule_repository import reset_default_repository
from fairnotice_api.escalation_store import reset_cases
from fairnotice_api.main import app
from fairnotice_api.notification_store import reset_notifications
from fairnotice_api.rate_limit import reset_buckets
from fairnotice_api.store import reset_receipts
from fairnotice_api.users import reset_user_data


@pytest.fixture
def client():
    reset_buckets()
    reset_default_repository()
    reset_cases()
    reset_default_monitor()
    reset_notifications()
    reset_receipts()
    reset_user_data()
    return TestClient(app)


@pytest.fixture
def headers():
    return {"X-API-Key": "dev-key-1"}


@pytest.fixture
def receipt_id(client, headers):
    payload = {
        "jurisdiction": "OH",
        "life_event": "involuntary_job_loss",
        "separation_date": "2026-06-15",
        "employer_size": 450,
        "separation_type": "involuntary",
        "household_size": 3,
        "monthly_income": 0,
        "current_health_coverage": True,
        "language_preference": "en",
    }
    response = client.post("/answers", json=payload, headers=headers)
    assert response.status_code == 200
    return response.json()["receipt_id"]


class TestCreateEscalation:
    def test_requires_user_consent(self, client, headers, receipt_id):
        response = client.post(
            "/escalations",
            json={"receipt_id": receipt_id, "user_consent": False},
            headers=headers,
        )
        assert response.status_code == 400

    def test_requires_existing_receipt(self, client, headers):
        response = client.post(
            "/escalations",
            json={"receipt_id": "fnr-missing", "user_consent": True},
            headers=headers,
        )
        assert response.status_code == 404

    def test_creates_factual_escalation(self, client, headers, receipt_id):
        response = client.post(
            "/escalations",
            json={
                "receipt_id": receipt_id,
                "reason": "My employer size changed",
                "user_consent": True,
            },
            headers=headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["receipt_id"] == receipt_id
        assert data["category"] == "factual"
        assert data["priority"] == "normal"
        assert data["status"] == "open"
        assert "sla_target" in data

    def test_emergency_triage_for_vulnerability_flag(self, client, headers):
        payload = {
            "jurisdiction": "OH",
            "life_event": "involuntary_job_loss",
            "separation_date": "2026-06-15",
            "employer_size": 50,
            "separation_type": "involuntary",
            "household_size": 1,
            "monthly_income": 0,
            "current_health_coverage": False,
            "domestic_violence_flag": True,
            "language_preference": "en",
        }
        receipt = client.post("/answers", json=payload, headers=headers).json()
        response = client.post(
            "/escalations",
            json={
                "receipt_id": receipt["receipt_id"],
                "reason": "Need help",
                "user_consent": True,
            },
            headers=headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["category"] == "emergency"
        assert data["priority"] == "urgent"

    def test_legal_triage_for_disputed_answer(self, client, headers, receipt_id):
        response = client.post(
            "/escalations",
            json={
                "receipt_id": receipt_id,
                "reason": "I disagree with the legal conclusion",
                "user_consent": True,
            },
            headers=headers,
        )
        assert response.status_code == 201
        assert response.json()["category"] == "legal"


class TestEscalationQueue:
    def test_list_open_cases(self, client, headers, receipt_id):
        client.post(
            "/escalations",
            json={"receipt_id": receipt_id, "reason": "question", "user_consent": True},
            headers=headers,
        )
        response = client.get("/escalations", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["receipt_id"] == receipt_id


class TestClaimAndResolve:
    def test_claim_and_resolve_updates_status(self, client, headers, receipt_id):
        create_resp = client.post(
            "/escalations",
            json={"receipt_id": receipt_id, "reason": "question", "user_consent": True},
            headers=headers,
        )
        case_id = create_resp.json()["case_id"]

        claim_resp = client.post(
            f"/escalations/{case_id}/claim",
            json={"navigator_id": "nav-1"},
            headers=headers,
        )
        assert claim_resp.status_code == 200
        assert claim_resp.json()["status"] == "claimed"
        assert claim_resp.json()["claimed_by"] == "nav-1"

        note_resp = client.post(
            f"/escalations/{case_id}/notes",
            json={"author": "nav-1", "text": "Called user to verify facts."},
            headers=headers,
        )
        assert note_resp.status_code == 200
        assert len(note_resp.json()["notes"]) == 1

        resolve_resp = client.post(
            f"/escalations/{case_id}/resolve",
            json={"resolution": "Facts verified; receipt updated."},
            headers=headers,
        )
        assert resolve_resp.status_code == 200
        data = resolve_resp.json()
        assert data["status"] == "resolved"
        assert data["resolved_at"] is not None
        assert data["resolution"] == "Facts verified; receipt updated."

    def test_cannot_claim_claimed_case(self, client, headers, receipt_id):
        create_resp = client.post(
            "/escalations",
            json={"receipt_id": receipt_id, "reason": "question", "user_consent": True},
            headers=headers,
        )
        case_id = create_resp.json()["case_id"]
        client.post(
            f"/escalations/{case_id}/claim",
            json={"navigator_id": "nav-1"},
            headers=headers,
        )
        response = client.post(
            f"/escalations/{case_id}/claim",
            json={"navigator_id": "nav-2"},
            headers=headers,
        )
        assert response.status_code == 400

    def test_resolve_with_updated_receipt(self, client, headers, receipt_id):
        create_resp = client.post(
            "/escalations",
            json={"receipt_id": receipt_id, "reason": "question", "user_consent": True},
            headers=headers,
        )
        case_id = create_resp.json()["case_id"]

        response = client.post(
            f"/escalations/{case_id}/resolve",
            json={"resolution": "Updated receipt generated.", "updated_receipt_id": receipt_id},
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["updated_receipt_id"] == receipt_id

    def test_resolve_with_missing_updated_receipt_fails(self, client, headers, receipt_id):
        create_resp = client.post(
            "/escalations",
            json={"receipt_id": receipt_id, "reason": "question", "user_consent": True},
            headers=headers,
        )
        case_id = create_resp.json()["case_id"]

        response = client.post(
            f"/escalations/{case_id}/resolve",
            json={
                "resolution": "Updated receipt generated.",
                "updated_receipt_id": "fnr-does-not-exist",
            },
            headers=headers,
        )
        assert response.status_code == 404
