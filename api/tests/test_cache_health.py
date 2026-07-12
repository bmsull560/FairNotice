"""Tests for the cache stub and health endpoint."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from fairnotice_api.cache import get_cache, reset_cache
from fairnotice_api.config import API_KEYS
from fairnotice_api.main import app
from fairnotice_api.rate_limit import reset_buckets
from fairnotice_api.store import reset_receipts
from fairnotice_api.users import reset_user_data


@pytest.fixture
def client():
    reset_buckets()
    reset_receipts()
    reset_user_data()
    reset_cache()
    API_KEYS.update({"dev-key-1", "dev-key-2"})
    return TestClient(app)


@pytest.fixture
def headers():
    return {"X-API-Key": "dev-key-1"}


class TestCache:
    def test_cache_get_and_set(self):
        cache = get_cache()
        cache.set("key", "value")
        assert cache.get("key") == "value"

    def test_cache_miss_returns_none(self):
        cache = get_cache()
        assert cache.get("missing") is None

    def test_cache_ttl_expires(self):
        cache = get_cache()
        cache.set("key", "value", ttl_seconds=-1)
        assert cache.get("key") is None

    def test_cache_stats(self):
        cache = get_cache()
        cache.clear()
        cache.set("key", "value")
        cache.get("key")
        cache.get("missing")
        stats = cache.stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["hit_rate"] == 0.5


class TestHealthEndpoint:
    def test_health_returns_metrics(self, client):
        response = client.get("/health")
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "uptime_seconds" in data
        assert data["supported_combinations"] >= 4
        assert "cache" in data
        assert "hit_rate" in data["cache"]

    def test_health_receipt_count_after_generation(self, client, headers):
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
        assert create_resp.status_code == 200

        health_resp = client.get("/health")
        assert health_resp.status_code == 200
        assert health_resp.json()["receipt_count"] == 1

    def test_ruleset_cache_populates_after_answer(self, client, headers):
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
        response = client.post("/answers", json=payload, headers=headers)
        assert response.status_code == 200

        cache = get_cache()
        assert cache.stats()["entries"] >= 1
        assert cache.get("ruleset:OH:involuntary_job_loss") is not None
