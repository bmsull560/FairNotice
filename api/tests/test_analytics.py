"""Tests for the analytics and feedback collection endpoints."""

import pytest
from fastapi.testclient import TestClient

from fairnotice_api.analytics import reset_analytics
from fairnotice_api.config import API_KEYS
from fairnotice_api.main import app
from fairnotice_api.rate_limit import reset_buckets
from fairnotice_api.store import reset_receipts
from fairnotice_api.users import reset_user_data

client = TestClient(app)

API_KEY = "dev-key-1"


def _headers():
    return {"X-API-Key": API_KEY}


def _register_and_login(email="analyst@example.com", password="password123"):
    client.post(
        "/auth/register",
        json={"email": email, "password": password},
        headers=_headers(),
    )
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
        headers=_headers(),
    )
    return response.json()["session_token"]


def _create_receipt(token=None):
    payload = {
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
    }
    headers = _headers()
    if token:
        headers["X-Session-Token"] = token
    response = client.post("/answers", json=payload, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def setup_function():
    reset_analytics()
    reset_receipts()
    reset_user_data()
    reset_buckets()
    API_KEYS.update({"dev-key-1", "dev-key-2"})


def test_submit_feedback():
    receipt = _create_receipt()

    response = client.post(
        "/analytics/events",
        json={
            "receipt_id": receipt["receipt_id"],
            "rating": 4,
            "understood_next_steps": True,
            "found_receipt_useful": True,
            "confusion_area": "deadlines",
        },
        headers=_headers(),
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["rating"] == 4
    assert data["confusion_area"] == "deadlines"


def test_metrics_reflect_receipts_and_feedback():
    _create_receipt()
    receipt = _create_receipt()

    client.post(
        "/analytics/events",
        json={
            "receipt_id": receipt["receipt_id"],
            "rating": 5,
            "understood_next_steps": True,
            "found_receipt_useful": True,
        },
        headers=_headers(),
    )

    response = client.get("/analytics/metrics", headers=_headers())
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["summary"]["total_receipts"] == 2
    assert data["summary"]["total_feedback_submissions"] == 1
    assert data["summary"]["average_rating"] == 5.0
    assert len(data["most_asked"]) == 1
    assert data["most_asked"][0]["count"] == 2


def test_metrics_filter_by_jurisdiction():
    _create_receipt()
    # Texas receipt requires the hiring_first_employee life event.
    payload = {
        "jurisdiction": "TX",
        "life_event": "hiring_first_employee",
        "hire_date": "2026-08-01",
        "employer_size": 1,
        "separation_type": "voluntary",
        "household_size": 1,
        "monthly_income": 5000,
        "current_health_coverage": False,
        "has_401k": False,
        "language_preference": "en",
    }
    response = client.post("/answers", json=payload, headers=_headers())
    assert response.status_code == 200, response.text

    response = client.get("/analytics/metrics?jurisdiction=TX", headers=_headers())
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["summary"]["total_receipts"] == 1
    assert data["most_asked"][0]["jurisdiction"] == "TX"


def test_escalation_event_recorded():
    receipt = _create_receipt()
    response = client.post(
        "/escalations",
        json={
            "receipt_id": receipt["receipt_id"],
            "reason": "I need to correct a fact",
            "user_consent": True,
        },
        headers=_headers(),
    )
    assert response.status_code == 201, response.text

    metrics = client.get("/analytics/metrics", headers=_headers()).json()
    assert metrics["summary"]["total_escalations"] == 1
    assert metrics["escalation_categories"].get("factual") == 1


def test_share_link_event_recorded():
    token = _register_and_login()
    receipt = _create_receipt(token)

    response = client.post(
        f"/receipts/{receipt['receipt_id']}/share",
        headers={**_headers(), "X-Session-Token": token},
    )
    assert response.status_code == 200, response.text

    metrics = client.get("/analytics/metrics", headers=_headers()).json()
    assert metrics["summary"]["total_receipts"] == 1


def test_quarterly_report():
    _create_receipt()
    response = client.get("/analytics/reports/quarterly", headers=_headers())
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["report_type"] == "quarterly"
    assert data["narrative"]["top_question"] is not None
    assert "Escalation rate is" in data["narrative"]["key_insight"]
    assert len(data["narrative"]["recommended_actions"]) > 0


def test_feedback_with_equity_dimensions():
    receipt = _create_receipt()

    response = client.post(
        "/analytics/events",
        json={
            "receipt_id": receipt["receipt_id"],
            "rating": 4,
            "understood_next_steps": True,
            "found_receipt_useful": True,
            "confusion_area": "deadlines",
            "equity_dimensions": {
                "language_preference": "es",
                "income_bracket": "low",
                "geographic_region": "rural",
            },
        },
        headers=_headers(),
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["equity_dimensions"] == {
        "language_preference": "es",
        "income_bracket": "low",
        "geographic_region": "rural",
    }


def test_metrics_disaggregated_by_equity_dimension():
    receipt = _create_receipt()
    client.post(
        "/analytics/events",
        json={
            "receipt_id": receipt["receipt_id"],
            "rating": 5,
            "understood_next_steps": True,
            "found_receipt_useful": True,
            "equity_dimensions": {"language_preference": "es"},
        },
        headers=_headers(),
    )

    response = client.get(
        "/analytics/metrics?dimension=language_preference", headers=_headers()
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["filters"]["dimension"] == "language_preference"
    assert "es" in data["equity_disaggregation"]["language_preference"]
    breakdown = data["equity_disaggregation"]["language_preference"]["es"]
    assert breakdown["count"] == 1
    assert breakdown["average_rating"] == 5.0
    assert breakdown["understood_yes"] == 1


def test_evaluation_report():
    _create_receipt()
    receipt = _create_receipt()
    client.post(
        "/analytics/events",
        json={
            "receipt_id": receipt["receipt_id"],
            "rating": 5,
            "understood_next_steps": True,
            "found_receipt_useful": True,
        },
        headers=_headers(),
    )

    response = client.get("/analytics/evaluations/report?pilot_id=oh-pilot", headers=_headers())
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["report_type"] == "pilot_evaluation"
    assert data["pilot_id"] == "oh-pilot"
    assert "outcome_metrics" in data
    assert "process_metrics" in data
    assert "equity_analysis" in data
    assert data["outcome_metrics"]["user_comprehension_score"]["value"] == 1.0
    assert len(data["recommendations"]) > 0


def test_variant_comparison():
    receipt = _create_receipt()
    client.post(
        "/analytics/events",
        json={
            "receipt_id": receipt["receipt_id"],
            "rating": 5,
            "understood_next_steps": True,
            "found_receipt_useful": True,
        },
        headers=_headers(),
    )

    response = client.get("/analytics/experiments/variants", headers=_headers())
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["experiment"] == "receipt_language_variant"
    assert "plain" in data["variants"]
    plain = data["variants"]["plain"]
    assert plain["receipts"] >= 1
    assert plain["feedback_count"] >= 1
    assert plain["average_rating"] == 5.0


def test_feedback_requires_valid_api_key():
    response = client.post(
        "/analytics/events",
        json={"receipt_id": "receipt-123", "rating": 3},
        headers={"X-API-Key": "bad-key"},
    )
    assert response.status_code == 401


def test_metrics_rate_limited():
    for _ in range(150):
        response = client.get("/analytics/metrics", headers=_headers())
        if response.status_code == 429:
            return
    pytest.fail("Expected rate limit to trigger")
