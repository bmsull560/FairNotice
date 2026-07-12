"""Tests for user accounts, authentication, receipt association, and sharing."""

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


def _register(client, headers, email="test@example.com", password="password123"):
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": password},
        headers=headers,
    )
    assert resp.status_code == 200
    return resp.json()["user"]["user_id"]


def _login(client, headers, email="test@example.com", password="password123"):
    resp = client.post(
        "/auth/login",
        json={"email": email, "password": password},
        headers=headers,
    )
    assert resp.status_code == 200
    return resp.json()["session_token"]


class TestRegistration:
    def test_register_creates_account(self, client, headers):
        response = client.post(
            "/auth/register",
            json={"email": "test@example.com", "password": "password123"},
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["user"]["email"] == "test@example.com"
        assert "hashed_password" not in data["user"]
        assert "user_id" in data["user"]

    def test_register_duplicate_email_fails(self, client, headers):
        _register(client, headers)
        response = client.post(
            "/auth/register",
            json={"email": "test@example.com", "password": "password123"},
            headers=headers,
        )
        assert response.status_code == 409


class TestLoginLogout:
    def test_login_returns_session_token(self, client, headers):
        _register(client, headers)
        token = _login(client, headers)
        assert len(token) > 0

    def test_login_with_wrong_password_fails(self, client, headers):
        _register(client, headers)
        response = client.post(
            "/auth/login",
            json={"email": "test@example.com", "password": "wrong"},
            headers=headers,
        )
        assert response.status_code == 401

    def test_logout_invalidates_session(self, client, headers):
        _register(client, headers)
        token = _login(client, headers)
        logout_resp = client.post(
            "/auth/logout",
            headers={**headers, "X-Session-Token": token},
        )
        assert logout_resp.status_code == 200

        me_resp = client.get(
            "/auth/me",
            headers={**headers, "X-Session-Token": token},
        )
        assert me_resp.status_code == 401


class TestReceiptAssociation:
    def test_create_answer_without_session_is_anonymous(self, client, headers):
        receipt = client.post(
            "/answers",
            json={
                "jurisdiction": "OH",
                "life_event": "involuntary_job_loss",
                "separation_date": "2026-06-15",
                "employer_size": 50,
                "separation_type": "involuntary",
                "household_size": 1,
                "monthly_income": 0,
                "current_health_coverage": False,
                "language_preference": "en",
            },
            headers=headers,
        ).json()
        assert receipt["owner_id"] is None

    def test_create_answer_with_session_sets_owner(self, client, headers):
        user_id = _register(client, headers)
        token = _login(client, headers)

        receipt = client.post(
            "/answers",
            json={
                "jurisdiction": "OH",
                "life_event": "involuntary_job_loss",
                "separation_date": "2026-06-15",
                "employer_size": 50,
                "separation_type": "involuntary",
                "household_size": 1,
                "monthly_income": 0,
                "current_health_coverage": False,
                "language_preference": "en",
            },
            headers={**headers, "X-Session-Token": token},
        ).json()
        assert receipt["owner_id"] == user_id

    def test_link_receipt_to_account(self, client, headers):
        user_id = _register(client, headers)
        token = _login(client, headers)

        receipt = client.post(
            "/answers",
            json={
                "jurisdiction": "OH",
                "life_event": "involuntary_job_loss",
                "separation_date": "2026-06-15",
                "employer_size": 50,
                "separation_type": "involuntary",
                "household_size": 1,
                "monthly_income": 0,
                "current_health_coverage": False,
                "language_preference": "en",
            },
            headers=headers,
        ).json()

        link_resp = client.post(
            f"/receipts/{receipt['receipt_id']}/link",
            headers={**headers, "X-Session-Token": token},
        )
        assert link_resp.status_code == 200
        assert link_resp.json()["owner_id"] == user_id

    def test_list_my_receipts(self, client, headers):
        _register(client, headers)
        token = _login(client, headers)

        client.post(
            "/answers",
            json={
                "jurisdiction": "OH",
                "life_event": "involuntary_job_loss",
                "separation_date": "2026-06-15",
                "employer_size": 50,
                "separation_type": "involuntary",
                "household_size": 1,
                "monthly_income": 0,
                "current_health_coverage": False,
                "language_preference": "en",
            },
            headers={**headers, "X-Session-Token": token},
        ).json()

        receipts = client.get(
            "/receipts/mine",
            headers={**headers, "X-Session-Token": token},
        ).json()
        assert len(receipts) == 1


class TestSharing:
    def test_share_receipt_and_view_shared(self, client, headers):
        _register(client, headers)
        token = _login(client, headers)

        receipt = client.post(
            "/answers",
            json={
                "jurisdiction": "OH",
                "life_event": "involuntary_job_loss",
                "separation_date": "2026-06-15",
                "employer_size": 50,
                "separation_type": "involuntary",
                "household_size": 1,
                "monthly_income": 0,
                "current_health_coverage": False,
                "language_preference": "en",
            },
            headers={**headers, "X-Session-Token": token},
        ).json()

        share_resp = client.post(
            f"/receipts/{receipt['receipt_id']}/share",
            headers={**headers, "X-Session-Token": token},
        )
        assert share_resp.status_code == 200
        share_token = share_resp.json()["share_token"]

        shared = client.get(
            f"/shared/{share_token}",
            headers=headers,
        ).json()
        assert shared["receipt_id"] == receipt["receipt_id"]
        assert "answer_summary" in shared

    def test_cannot_share_unowned_receipt(self, client, headers):
        _register(client, headers, email="owner@example.com")
        owner_token = _login(client, headers, email="owner@example.com")

        receipt = client.post(
            "/answers",
            json={
                "jurisdiction": "OH",
                "life_event": "involuntary_job_loss",
                "separation_date": "2026-06-15",
                "employer_size": 50,
                "separation_type": "involuntary",
                "household_size": 1,
                "monthly_income": 0,
                "current_health_coverage": False,
                "language_preference": "en",
            },
            headers={**headers, "X-Session-Token": owner_token},
        ).json()

        _register(client, headers, email="other@example.com")
        other_token = _login(client, headers, email="other@example.com")

        share_resp = client.post(
            f"/receipts/{receipt['receipt_id']}/share",
            headers={**headers, "X-Session-Token": other_token},
        )
        assert share_resp.status_code == 403


class TestPrivacyAndExport:
    def test_update_privacy_settings(self, client, headers):
        _register(client, headers)
        token = _login(client, headers)

        patch_resp = client.patch(
            "/auth/users/me/privacy",
            json={"privacy_settings": {"language_preference": "es", "email_notifications": False, "sms_notifications": True, "share_expiry_days": 7}},
            headers={**headers, "X-Session-Token": token},
        )
        assert patch_resp.status_code == 200
        data = patch_resp.json()
        assert data["privacy_settings"]["language_preference"] == "es"
        assert data["privacy_settings"]["email_notifications"] is False

    def test_export_user_data(self, client, headers):
        _register(client, headers)
        token = _login(client, headers)

        receipt = client.post(
            "/answers",
            json={
                "jurisdiction": "OH",
                "life_event": "involuntary_job_loss",
                "separation_date": "2026-06-15",
                "employer_size": 50,
                "separation_type": "involuntary",
                "household_size": 1,
                "monthly_income": 0,
                "current_health_coverage": False,
                "language_preference": "en",
            },
            headers={**headers, "X-Session-Token": token},
        ).json()

        export = client.get(
            "/auth/users/me/export",
            headers={**headers, "X-Session-Token": token},
        ).json()
        assert export["user"]["email"] == "test@example.com"
        assert len(export["receipts"]) == 1
        assert export["receipts"][0]["receipt_id"] == receipt["receipt_id"]
        assert "hashed_password" not in export["user"]
