"""Tests for the claims read API."""

from fastapi.testclient import TestClient


def test_list_claims(client: TestClient):
    claims = client.get("/api/claims").json()
    assert len(claims) == 25
    assert [claim["claim_id"] for claim in claims] == sorted(
        claim["claim_id"] for claim in claims
    )
    assert claims[0] == {
        "claim_id": "CLM-1001",
        "customer_name": "Maya Patel",
        "claim_type": "trip_delay",
        "summary": "Flight home canceled by the airline, rebooked the next morning",
        "amount_claimed": 420.0,
        "submitted_on": "2026-06-24",
        "status": "waiting",
        "decision": None,
        "payout": None,
    }
    assert {claim["status"] for claim in claims} == {"waiting"}


def test_get_claim(client: TestClient):
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["story"].startswith("My flight home from Rome")
    assert len(claim["items"]) == 3
    assert len(claim["documents"]) == 4
    assert claim["status"] == "waiting"
    assert claim["decision"] is None


def test_get_policy(client: TestClient):
    policy = client.get("/api/policies/POL-2001").json()
    assert policy["plan"] == "premium"
    assert policy["add_ons"] == []
    assert policy["trip"]["destination"] == "Rome, Italy"
    assert policy["trip"]["returns_on"] == "2026-06-18"


def test_get_claim_history_excludes_personal_details(client: TestClient):
    response = client.get("/api/customers/CUS-3001/claims")
    assert response.json() == [
        {
            "claim_id": "CLM-0412",
            "filed_on": "2024-08-19",
            "incident_date": "2024-08-09",
            "claim_type": "baggage_delay",
            "summary": "Checked bag arrived 30 hours late in Lisbon",
            "outcome": "approved",
            "amount_paid": 140.0,
        }
    ]
    body = response.text
    for field in ("email", "phone", "address", "date_of_birth"):
        assert field not in body


def test_unknown_records_return_404(client: TestClient):
    assert client.get("/api/claims/CLM-9999").status_code == 404
    assert client.get("/api/policies/POL-9999").status_code == 404
    assert client.get("/api/customers/CUS-9999/claims").status_code == 404
