"""Tests for the source catalog endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from fairnotice.source_catalog import reset_default_catalog
from fairnotice_api.config import API_KEYS
from fairnotice_api.main import app
from fairnotice_api.rate_limit import reset_buckets


@pytest.fixture
def client():
    reset_buckets()
    reset_default_catalog()
    API_KEYS.update({"dev-key-1", "dev-key-2"})
    return TestClient(app)


@pytest.fixture
def headers():
    return {"X-API-Key": "dev-key-1"}


class TestSourceCatalogSeed:
    def test_seed_catalog(self, client, headers):
        response = client.post("/sources/catalog/seed", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["sources_ingested"] == 4
        assert data["status"] == "completed"
        assert data["ingestion_id"].startswith("ing-")


class TestSourceCatalogSearch:
    def test_search_by_query(self, client, headers):
        client.post("/sources/catalog/seed", headers=headers)
        response = client.get("/sources/catalog/search?query=COBRA", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert len(data) >= 1
        assert any("COBRA" in (source.get("title") or "").upper() for source in data)

    def test_search_by_jurisdiction(self, client, headers):
        client.post("/sources/catalog/seed", headers=headers)
        response = client.get("/sources/catalog/search?jurisdiction=US", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert len(data) == 4
        assert all(source["jurisdiction"] == "US" for source in data)

    def test_search_by_type(self, client, headers):
        client.post("/sources/catalog/seed", headers=headers)
        response = client.get(
            "/sources/catalog/search?source_type=regulation", headers=headers
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert len(data) == 1
        assert data[0]["source_type"] == "regulation"

    def test_search_no_results(self, client, headers):
        client.post("/sources/catalog/seed", headers=headers)
        response = client.get(
            "/sources/catalog/search?query=not-in-catalog", headers=headers
        )
        assert response.status_code == 200, response.text
        assert response.json() == []


class TestSourceCatalogRuns:
    def test_list_ingestion_runs(self, client, headers):
        client.post("/sources/catalog/seed", headers=headers)
        response = client.get("/sources/catalog/runs", headers=headers)
        assert response.status_code == 200, response.text
        data = response.json()
        assert len(data) >= 1
        assert data[0]["source_system"] == "federal_seed"
        assert data[0]["status"] == "completed"

    def test_unauthorized_request_returns_401(self, client):
        response = client.get("/sources/catalog/runs")
        assert response.status_code == 401
