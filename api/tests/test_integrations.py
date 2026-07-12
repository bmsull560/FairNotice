"""Tests for third-party integrator endpoints."""

import pytest
from fastapi.testclient import TestClient

from fairnotice_api.config import API_KEYS
from fairnotice_api.integrations import reset_integrations
from fairnotice_api.main import app
from fairnotice_api.rate_limit import reset_buckets


@pytest.fixture
def client():
    reset_buckets()
    reset_integrations()
    API_KEYS.update({"dev-key-1", "dev-key-2"})
    return TestClient(app)


@pytest.fixture
def headers():
    return {"X-API-Key": "dev-key-1"}


class TestIntegrations:
    def test_create_webhook_subscription(self, client, headers):
        response = client.post(
            "/integrations/webhooks",
            json={"url": "https://example.com/webhook", "events": ["receipt.generated"]},
            headers=headers,
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["subscription_id"].startswith("wh-")
        assert data["url"] == "https://example.com/webhook"
        assert "receipt.generated" in data["events"]

    def test_list_webhook_subscriptions(self, client, headers):
        client.post(
            "/integrations/webhooks",
            json={"url": "https://example.com/webhook", "events": ["rule.changed"]},
            headers=headers,
        )
        response = client.get("/integrations/webhooks", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert len(data) == 1
        assert data[0]["url"] == "https://example.com/webhook"

    def test_delete_webhook_subscription(self, client, headers):
        create_resp = client.post(
            "/integrations/webhooks",
            json={"url": "https://example.com/webhook"},
            headers=headers,
        )
        subscription_id = create_resp.json()["subscription_id"]

        delete_resp = client.delete(
            f"/integrations/webhooks/{subscription_id}", headers=headers
        )
        assert delete_resp.status_code == 204

        list_resp = client.get("/integrations/webhooks", headers=headers)
        assert len(list_resp.json()) == 0

    def test_sandbox_receipt(self, client, headers):
        response = client.get("/integrations/sandbox/receipt", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["sandbox"] is True
        assert data["receipt_id"] == "fnr-sandbox-example"

    def test_integration_policy(self, client, headers):
        response = client.get("/integrations/policy", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["api_version"] == "v1"
        assert data["breaking_change_notice_days"] == 90
        assert "/openapi.json" in data["openapi_url"]

    def test_rotate_api_key(self, client, headers):
        response = client.post(
            "/integrations/keys/rotate",
            json={"name": "CI test key"},
            headers=headers,
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["name"] == "CI test key"
        assert data["api_key"].startswith("fn-")

        # Old key should no longer work.
        old_key_response = client.get("/combinations", headers={"X-API-Key": "dev-key-1"})
        assert old_key_response.status_code == 401

        # New key should work.
        new_key_response = client.get(
            "/combinations", headers={"X-API-Key": data["api_key"]}
        )
        assert new_key_response.status_code == 200
