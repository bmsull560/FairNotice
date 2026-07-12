"""Tests for the dependency map and authority chain endpoints."""

from fastapi.testclient import TestClient

from fairnotice_api.main import app
from fairnotice_api.rate_limit import reset_buckets
from fairnotice_api.store import reset_receipts
from fairnotice_api.users import reset_user_data

client = TestClient(app)

API_KEY = "dev-key-1"


def _headers():
    return {"X-API-Key": API_KEY}


def _create_receipt():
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
    response = client.post("/answers", json=payload, headers=_headers())
    assert response.status_code == 200, response.text
    return response.json()


def setup_function():
    reset_receipts()
    reset_user_data()
    reset_buckets()


def test_dependency_graph_returns_nodes_and_edges():
    response = client.get("/dependencies", headers=_headers())
    assert response.status_code == 200, response.text
    data = response.json()
    assert "nodes" in data
    assert "edges" in data

    rule_nodes = [n for n in data["nodes"] if n["type"] == "rule"]
    assert len(rule_nodes) >= 3

    edges = data["edges"]
    assert any(e["type"] == "cites" for e in edges)


def test_authority_chain_for_receipt():
    receipt = _create_receipt()
    response = client.get(
        f"/receipts/{receipt['receipt_id']}/authority-chain",
        headers=_headers(),
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["receipt_id"] == receipt["receipt_id"]
    assert len(data["applied_rules"]) > 0
    assert data["applied_rules"][0]["rule_id"]
    assert data["applied_rules"][0]["sources"]


def test_authority_chain_for_missing_receipt():
    response = client.get("/receipts/missing-id/authority-chain", headers=_headers())
    assert response.status_code == 404


def test_dependency_graph_requires_api_key():
    response = client.get("/dependencies", headers={"X-API-Key": "bad-key"})
    assert response.status_code == 401
