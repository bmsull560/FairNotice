"""Tests for security headers, abuse monitoring, and rate limiting."""

from fastapi.testclient import TestClient

from fairnotice_api.main import app
from fairnotice_api.rate_limit import reset_buckets
from fairnotice_api.security import get_abuse_monitor

client = TestClient(app)

API_KEY = "dev-key-1"


def _headers():
    return {"X-API-Key": API_KEY}


def setup_function():
    reset_buckets()
    get_abuse_monitor().reset()


def test_security_headers_present():
    response = client.get("/combinations", headers=_headers())
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in response.headers
    assert "Referrer-Policy" in response.headers


def test_abuse_summary_tracks_rate_limit_violations():
    # Exhaust the rate limit.
    for _ in range(120):
        response = client.get("/combinations", headers=_headers())
        if response.status_code == 429:
            break

    summary_response = client.get("/admin/security/abuse-summary", headers=_headers())
    assert summary_response.status_code == 200, summary_response.text
    data = summary_response.json()
    assert data["violation_counts"]
    assert any(v["api_key"] == API_KEY for v in data["violation_counts"])


def test_abuse_summary_requires_api_key():
    response = client.get("/admin/security/abuse-summary")
    assert response.status_code == 401
