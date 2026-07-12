"""Tests for the Login.gov-style federated identity stub."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from fairnotice_api.config import API_KEYS
from fairnotice_api.main import app
from fairnotice_api.rate_limit import reset_buckets
from fairnotice_api.users import reset_user_data


@pytest.fixture
def client():
    reset_buckets()
    reset_user_data()
    API_KEYS.update({"dev-key-1", "dev-key-2"})
    return TestClient(app)


@pytest.fixture
def headers():
    return {"X-API-Key": "dev-key-1"}


class TestLoginGovStub:
    def test_initiate_returns_authorization_url(self, client, headers):
        response = client.get("/auth/login-gov", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["identity_provider"] == "login.gov-stub"
        assert data["state"]
        assert data["state"] in data["authorization_url"]
        assert data["authorization_url"].startswith("https://idp.example.gov")

    def test_callback_creates_verified_user(self, client, headers):
        initiate = client.get("/auth/login-gov", headers=headers)
        state = initiate.json()["state"]

        response = client.post(
            "/auth/login-gov/callback",
            headers=headers,
            json={
                "email": "citizen@example.gov",
                "state": state,
                "state_id_verified": True,
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["session_token"]
        assert data["user"]["email"] == "citizen@example.gov"
        assert data["user"]["state_id_verified"] is True

    def test_callback_with_invalid_state_fails(self, client, headers):
        response = client.post(
            "/auth/login-gov/callback",
            headers=headers,
            json={
                "email": "citizen@example.gov",
                "state": "not-a-real-state",
                "state_id_verified": True,
            },
        )
        assert response.status_code == 400

    def test_callback_state_cannot_be_reused(self, client, headers):
        initiate = client.get("/auth/login-gov", headers=headers)
        state = initiate.json()["state"]

        first = client.post(
            "/auth/login-gov/callback",
            headers=headers,
            json={"email": "a@example.gov", "state": state},
        )
        assert first.status_code == 200

        second = client.post(
            "/auth/login-gov/callback",
            headers=headers,
            json={"email": "a@example.gov", "state": state},
        )
        assert second.status_code == 400

    def test_unauthenticated_request_returns_401(self, client):
        response = client.get("/auth/login-gov")
        assert response.status_code == 401
