"""Tests for the navigator network endpoints."""

import pytest
from fastapi.testclient import TestClient

from fairnotice_api.config import API_KEYS
from fairnotice_api.main import app
from fairnotice_api.navigators import reset_navigators
from fairnotice_api.rate_limit import reset_buckets


@pytest.fixture
def client():
    reset_buckets()
    reset_navigators()
    API_KEYS.update({"dev-key-1", "dev-key-2"})
    return TestClient(app)


@pytest.fixture
def headers():
    return {"X-API-Key": "dev-key-1"}


class TestNavigators:
    def test_list_navigators(self, client, headers):
        response = client.get("/navigators/navigators", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert len(data) >= 1

    def test_route_case(self, client, headers):
        response = client.post(
            "/navigators/route",
            json={
                "jurisdiction": "OH",
                "language_preference": "en",
                "specialization": "job_loss",
            },
            headers=headers,
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["routed"] is True
        assert data["navigator_id"].startswith("nav-")
        assert "match_score" in data

    def test_route_case_no_match(self, client, headers):
        response = client.post(
            "/navigators/route",
            json={
                "jurisdiction": "CA",
                "language_preference": "fr",
            },
            headers=headers,
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["routed"] is False
        assert "fallback" in data

    def test_create_navigator(self, client, headers):
        response = client.post(
            "/navigators/navigators",
            json={
                "name": "Test Navigator",
                "email": "test@example.org",
                "org_id": "pilot-legal-aid",
                "jurisdictions": ["OH"],
                "languages": ["en"],
            },
            headers=headers,
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["name"] == "Test Navigator"
        assert data["navigator_id"].startswith("nav-")

    def test_quality_sample(self, client, headers):
        response = client.get("/navigators/quality/sample?count=2", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert len(data) == 2
        assert "navigator_id" in data[0]
