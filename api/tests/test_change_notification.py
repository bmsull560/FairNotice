"""Tests for the change notification service."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from fairnotice.change_monitor import reset_default_monitor
from fairnotice.rule_repository import reset_default_repository
from fairnotice_api.config import API_KEYS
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
    API_KEYS.update({"dev-key-1", "dev-key-2"})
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


class TestSimulateChange:
    def test_simulate_change_creates_pending_event(self, client, headers):
        response = client.post(
            "/changes/simulate?citation=29%20U.S.C.%20%C2%A7%201162",
            json={
                "description": "COBRA election period extended.",
                "rule_id": "cobra-election-60day",
                "old_version": "3.2.1",
                "new_version": "3.3.0",
            },
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["source_citation"] == "29 U.S.C. § 1162"
        assert data["change_type"] == "amendment"

        pending = client.get("/changes/pending", headers=headers).json()
        assert any(event["event_id"] == data["event_id"] for event in pending)


class TestApplyChanges:
    def test_apply_creates_notifications_for_affected_receipts(
        self, client, headers, receipt_id
    ):
        client.post(
            "/changes/simulate?citation=29%20U.S.C.%20%C2%A7%201162",
            json={"description": "COBRA election period extended."},
            headers=headers,
        )

        apply_resp = client.post("/changes/apply", headers=headers)
        assert apply_resp.status_code == 200
        data = apply_resp.json()
        assert data["events_applied"] == 1
        assert data["notifications_created"] == 1
        assert receipt_id in data["affected_receipt_ids"]

        notifications = client.get(
            f"/changes/notifications?receipt_id={receipt_id}", headers=headers
        ).json()
        assert len(notifications) == 1
        assert notifications[0]["receipt_id"] == receipt_id
        assert "30-day correction period" in notifications[0]["message"]
        assert notifications[0]["status"] == "unread"

    def test_apply_only_affects_receipts_citing_source(self, client, headers):
        # Create a receipt that does NOT cite the changed source.
        payload = {
            "jurisdiction": "OH",
            "life_event": "involuntary_job_loss",
            "separation_date": "2026-06-15",
            "employer_size": 50,
            "separation_type": "involuntary",
            "household_size": 2,
            "monthly_income": 5000,
            "current_health_coverage": False,
            "language_preference": "en",
        }
        other_receipt = client.post("/answers", json=payload, headers=headers).json()

        client.post(
            "/changes/simulate?citation=29%20U.S.C.%20%C2%A7%201162",
            json={"description": "COBRA election period extended."},
            headers=headers,
        )

        apply_resp = client.post("/changes/apply", headers=headers)
        data = apply_resp.json()
        assert data["events_applied"] == 1
        assert data["notifications_created"] == 0
        assert other_receipt["receipt_id"] not in data["affected_receipt_ids"]


class TestNotificationDelivery:
    def test_deliver_notification(self, client, headers, receipt_id):
        client.post(
            "/changes/simulate?citation=29%20U.S.C.%20%C2%A7%201162",
            json={"description": "COBRA election period extended."},
            headers=headers,
        )
        client.post("/changes/apply", headers=headers)

        notifications = client.get("/changes/notifications", headers=headers).json()
        notification_id = notifications[0]["notification_id"]

        deliver_resp = client.post(
            f"/changes/notifications/{notification_id}/deliver",
            params={"recipient": "test@example.com", "channels": ["email"]},
            headers=headers,
        )
        assert deliver_resp.status_code == 200, deliver_resp.text
        data = deliver_resp.json()
        assert len(data["attempts"]) == 1
        assert data["attempts"][0]["status"] == "sent"


class TestNotificationAcknowledgement:
    def test_acknowledge_notification(self, client, headers, receipt_id):
        client.post(
            "/changes/simulate?citation=29%20U.S.C.%20%C2%A7%201162",
            json={"description": "COBRA election period extended."},
            headers=headers,
        )
        client.post("/changes/apply", headers=headers)

        notifications = client.get("/changes/notifications", headers=headers).json()
        notification_id = notifications[0]["notification_id"]

        ack_resp = client.post(
            f"/changes/notifications/{notification_id}/acknowledge",
            headers=headers,
        )
        assert ack_resp.status_code == 200
        assert ack_resp.json()["status"] == "acknowledged"


class TestReceiptAffectedBy:
    def test_returns_applied_events_for_receipt(self, client, headers, receipt_id):
        client.post(
            "/changes/simulate?citation=29%20U.S.C.%20%C2%A7%201162",
            json={"description": "COBRA election period extended."},
            headers=headers,
        )
        client.post("/changes/apply", headers=headers)

        response = client.get(
            f"/changes/receipts/{receipt_id}/affected-by",
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["source_citation"] == "29 U.S.C. § 1162"

    def test_check_with_mock_feed_returns_empty_by_default(self, client, headers):
        response = client.post("/changes/check", headers=headers)
        assert response.status_code == 200
        assert response.json() == []
