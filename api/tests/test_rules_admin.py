"""Tests for the agency rule editor admin endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from fairnotice.change_monitor import reset_default_monitor
from fairnotice.rule_repository import reset_default_repository
from fairnotice_api.analytics import reset_analytics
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
    reset_analytics()
    API_KEYS.update({"dev-key-1", "dev-key-2"})
    return TestClient(app)


@pytest.fixture
def headers():
    return {"X-API-Key": "dev-key-1"}


class TestRuleEditor:
    def test_list_editable_rules(self, client, headers):
        response = client.get("/admin/rules", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        assert any(r["rule_id"] == "cobra-election-60day" for r in data)

    def test_get_rule(self, client, headers):
        response = client.get("/admin/rules/cobra-election-60day", headers=headers)
        assert response.status_code == 200
        assert response.json()["rule_id"] == "cobra-election-60day"

    def test_get_rule_history(self, client, headers):
        response = client.get("/admin/rules/cobra-election-60day/versions", headers=headers)
        assert response.status_code == 200
        assert len(response.json()["versions"]) >= 1

    def test_create_rule(self, client, headers):
        payload = {
            "rule_id": "test-new-rule",
            "version": "1.0.0",
            "effective_date": "2024-01-01",
            "category": "Test",
            "description": "A new test rule.",
            "conditions": {
                "boolean": "and",
                "conditions": [
                    {"field": "employer_size", "operator": "gte", "value": 10}
                ],
            },
            "actions": {"answer": "You may qualify."},
            "sources": [{"citation": "Test Source"}],
            "authority_status": "agency_guidance",
            "maintainer": "tester@example.com",
        }
        response = client.post("/admin/rules", json=payload, headers=headers)
        assert response.status_code == 201
        assert response.json()["status"] == "draft"

    def test_approval_workflow(self, client, headers):
        # Create draft
        payload = {
            "rule_id": "approval-test-rule",
            "version": "1.0.0",
            "effective_date": "2024-01-01",
            "category": "Test",
            "description": "Approval test.",
            "conditions": {"boolean": "and", "conditions": []},
            "actions": {"answer": "Yes."},
            "sources": [],
            "authority_status": "agency_guidance",
            "maintainer": "tester@example.com",
        }
        create_resp = client.post("/admin/rules", json=payload, headers=headers)
        assert create_resp.status_code == 201

        # Submit for approval
        submit_resp = client.post(
            "/admin/rules/approval-test-rule/submit", headers=headers
        )
        assert submit_resp.status_code == 200
        assert submit_resp.json()["status"] == "pending"

        # Approve
        approve_resp = client.post(
            "/admin/rules/approval-test-rule/approve?approver=boss@example.com&notes=LGTM",
            headers=headers,
        )
        assert approve_resp.status_code == 200
        assert approve_resp.json()["status"] == "published"
        assert approve_resp.json()["approved_by"] == "boss@example.com"

    def test_archive_rule(self, client, headers):
        response = client.post(
            "/admin/rules/cobra-election-60day/archive", headers=headers
        )
        assert response.status_code == 200
        assert response.json()["status"] == "archived"

    def test_validate_ruleset(self, client, headers):
        payload = {
            "jurisdiction": "OH",
            "life_event": "involuntary_job_loss",
            "sample_facts": {
                "jurisdiction": "OH",
                "life_event": "involuntary_job_loss",
                "separation_date": "2026-06-15",
                "employer_size": 450,
                "separation_type": "involuntary",
                "household_size": 3,
                "monthly_income": 0,
                "current_health_coverage": True,
                "has_401k": False,
                "language_preference": "en",
            },
        }
        response = client.post("/admin/rules/rulesets/validate", json=payload, headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["jurisdiction"] == "OH"
        assert data["life_event"] == "involuntary_job_loss"
        assert data["total_rules"] >= 1
        assert data["sample_evaluation"]["ok"] is True

    def test_validate_ruleset_missing_params(self, client, headers):
        response = client.post(
            "/admin/rules/rulesets/validate",
            json={"jurisdiction": "OH"},
            headers=headers,
        )
        assert response.status_code == 400

    def test_low_confidence_rules_review(self, client, headers):
        response = client.get("/admin/rules/review/low-confidence?threshold=1.0", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert all(r["confidence"] < 1.0 for r in data)
        assert all(r["status"] == "published" for r in data)

    def test_pilot_feedback_review_empty(self, client, headers):
        response = client.get("/admin/rules/review/pilot-feedback?days=30", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["period_days"] == 30
        assert data["total_feedback"] == 0
        assert "summary" in data
