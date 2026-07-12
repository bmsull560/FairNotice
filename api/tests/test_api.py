"""Tests for the FairNotice Open Legal-Answer API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from fairnotice_api.config import RATE_LIMIT_REQUESTS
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


class TestAuthentication:
    def test_missing_key_returns_401(self, client):
        response = client.get("/changes")
        assert response.status_code == 401

    def test_invalid_key_returns_401(self, client):
        response = client.get("/changes", headers={"X-API-Key": "bad-key"})
        assert response.status_code == 401

    def test_valid_key_returns_200(self, client, headers):
        response = client.get("/changes", headers=headers)
        assert response.status_code == 200


class TestCreateAnswer:
    def test_post_answer_returns_receipt(self, client, headers):
        payload = {
            "jurisdiction": "OH",
            "life_event": "involuntary_job_loss",
            "separation_date": "2026-06-15",
            "employer_size": 450,
            "separation_type": "involuntary",
            "household_size": 3,
            "monthly_income": 0,
            "current_health_coverage": True,
            "has_401k": True,
            "language_preference": "es",
        }
        response = client.post("/answers", json=payload, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["receipt_id"].startswith("fnr-")
        assert data["jurisdiction"] == "OH"
        assert "COBRA" in data["elements"]["answer"]
        assert "SNAP" in data["elements"]["answer"]
        assert "Unemployment" in data["elements"]["answer"]

    def test_post_texas_first_hire_returns_receipt(self, client, headers):
        payload = {
            "jurisdiction": "TX",
            "life_event": "hiring_first_employee",
            "separation_date": "2026-08-01",
            "employer_size": 1,
            "language_preference": "en",
        }
        response = client.post("/answers", json=payload, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["receipt_id"].startswith("fnr-")
        assert data["jurisdiction"] == "TX"
        assert data["life_event"] == "hiring_first_employee"
        answer = data["elements"]["answer"]
        assert "EIN" in answer
        assert "I-9" in answer
        assert "New Hire Reporting" in answer

    def test_post_unsupported_jurisdiction_returns_400(self, client, headers):
        payload = {
            "jurisdiction": "CA",
            "life_event": "involuntary_job_loss",
            "separation_date": "2026-06-15",
            "employer_size": 50,
            "separation_type": "involuntary",
            "household_size": 1,
            "monthly_income": 0,
            "current_health_coverage": False,
        }
        response = client.post("/answers", json=payload, headers=headers)
        assert response.status_code == 400


class TestListCombinations:
    def test_list_combinations(self, client, headers):
        response = client.get("/combinations", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert {"jurisdiction": "OH", "life_event": "involuntary_job_loss"} in data
        assert {"jurisdiction": "TX", "life_event": "hiring_first_employee"} in data


class TestReadAnswer:
    def test_get_answer_retrieves_cached_receipt(self, client, headers):
        payload = {
            "jurisdiction": "OH",
            "life_event": "involuntary_job_loss",
            "separation_date": "2026-06-15",
            "employer_size": 50,
            "separation_type": "involuntary",
            "household_size": 1,
            "monthly_income": 0,
            "current_health_coverage": False,
            "language_preference": "en",
        }
        create_resp = client.post("/answers", json=payload, headers=headers)
        receipt_id = create_resp.json()["receipt_id"]

        get_resp = client.get(f"/answers/{receipt_id}", headers=headers)
        assert get_resp.status_code == 200
        assert get_resp.json()["receipt_id"] == receipt_id

    def test_get_missing_answer_returns_404(self, client, headers):
        response = client.get("/answers/does-not-exist", headers=headers)
        assert response.status_code == 404


class TestSourceVerification:
    def test_verify_known_source(self, client, headers):
        citation = "29 U.S.C. § 1162"
        response = client.get(
            f"/sources/{citation}",
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["citation"] == citation
        assert data["rule_id"] == "cobra-election-60day"

    def test_verify_unknown_source_returns_404(self, client, headers):
        response = client.get("/sources/Not-A-Real-Source", headers=headers)
        assert response.status_code == 404


class TestRuleVersions:
    def test_list_rule_versions(self, client, headers):
        response = client.get("/rules/cobra-election-60day/versions", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["rule_id"] == "cobra-election-60day"
        assert len(data["versions"]) == 1
        assert data["versions"][0]["version"] == "3.2.1"

    def test_unknown_rule_versions_returns_404(self, client, headers):
        response = client.get("/rules/not-a-rule/versions", headers=headers)
        assert response.status_code == 404


class TestChangeFeed:
    def test_change_feed_returns_legal_version_and_events(self, client, headers):
        response = client.get("/ruleset-changes", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "legal_version" in data
        assert "events" in data
        assert len(data["events"]) >= 3


class TestRateLimiting:
    def test_rate_limit_triggers_429(self, client, headers):
        # Exhaust the limit for the dev key.
        for _ in range(RATE_LIMIT_REQUESTS):
            resp = client.get("/changes", headers=headers)
            assert resp.status_code == 200

        # Next request should be rate limited.
        resp = client.get("/changes", headers=headers)
        assert resp.status_code == 429

    def test_rate_limit_is_per_key(self, client):
        # Burn the limit on key 1.
        for _ in range(RATE_LIMIT_REQUESTS):
            client.get("/changes", headers={"X-API-Key": "dev-key-1"})

        # Key 2 should still be allowed.
        resp = client.get("/changes", headers={"X-API-Key": "dev-key-2"})
        assert resp.status_code == 200
