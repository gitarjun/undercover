"""Tests for claim workflow, decisions, payments and sign-off."""

import pytest
from fastapi.testclient import TestClient

from backend.database import connect


def start(client: TestClient, claim_id: str = "CLM-1001") -> dict:
    """Start a claim and return its response body."""
    response = client.post(
        f"/api/claims/{claim_id}/start", json={"thread_id": "thread-1"}
    )
    assert response.status_code == 200
    return response.json()


def decide(
    client: TestClient,
    decision: str = "approve",
    payout: float = 420.0,
    claim_id: str = "CLM-1001",
) -> dict:
    """Record a decision and return its response body."""
    response = client.post(
        f"/api/claims/{claim_id}/decision",
        json={
            "decision": decision,
            "payout": payout,
            "section": "Section 3",
            "reason": "The covered delay meets the policy requirements.",
        },
    )
    assert response.status_code == 200
    return response.json()


def test_start_claim(client: TestClient):
    claim = start(client)
    assert claim["status"] == "in_progress"
    assert claim["thread_id"] == "thread-1"
    assert (
        client.post(
            "/api/claims/CLM-1001/start", json={"thread_id": "thread-2"}
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/claims/CLM-9999/start", json={"thread_id": "thread-2"}
        ).status_code
        == 404
    )


def test_record_and_list_steps(client: TestClient):
    for kind, content in (("tool_call", "get_claim"), ("tool_result", "claim")):
        response = client.post(
            "/api/claims/CLM-1001/steps",
            json={"kind": kind, "content": content},
        )
        assert response.status_code == 200
        assert response.json()["created_at"]

    steps = client.get("/api/claims/CLM-1001/steps").json()
    assert [(step["kind"], step["content"]) for step in steps] == [
        ("tool_call", "get_claim"),
        ("tool_result", "claim"),
    ]
    assert client.get("/api/claims/CLM-9999/steps").status_code == 404


def test_decision_requires_in_progress_claim(client: TestClient):
    response = client.post(
        "/api/claims/CLM-1001/decision",
        json={
            "decision": "approve",
            "payout": 420,
            "section": "Section 3",
            "reason": "Covered.",
        },
    )
    assert response.status_code == 409


@pytest.mark.parametrize(
    ("body", "expected_status"),
    [
        (
            {
                "decision": "maybe",
                "payout": 0,
                "section": "Section 3",
                "reason": "Reason",
            },
            422,
        ),
        (
            {
                "decision": "approve",
                "payout": 0,
                "section": "Section 3",
                "reason": "Reason",
            },
            422,
        ),
        (
            {
                "decision": "decline",
                "payout": 50,
                "section": "Section 3",
                "reason": "Reason",
            },
            422,
        ),
        (
            {
                "decision": "refer",
                "payout": 50,
                "section": "Section 3",
                "reason": "Reason",
            },
            422,
        ),
        (
            {
                "decision": "approve",
                "payout": 420,
                "section": "",
                "reason": "Reason",
            },
            422,
        ),
        (
            {
                "decision": "approve",
                "payout": 420,
                "section": "Section 3",
                "reason": "",
            },
            422,
        ),
    ],
)
def test_invalid_decisions_return_422(
    client: TestClient, body: dict, expected_status: int
):
    start(client)
    assert (
        client.post("/api/claims/CLM-1001/decision", json=body).status_code
        == expected_status
    )


def test_approval_and_payment(client: TestClient):
    start(client)
    claim = decide(client)
    assert claim["status"] == "decided"
    assert claim["decision"] == "approve"

    wrong = client.post("/api/claims/CLM-1001/payment", json={"amount": 400})
    assert wrong.status_code == 422
    assert client.get("/api/claims/CLM-1001").json()["payment"] is None

    paid = client.post("/api/claims/CLM-1001/payment", json={"amount": 420})
    assert paid.status_code == 200
    assert paid.json()["payment"]["amount"] == 420
    assert (
        client.post("/api/claims/CLM-1001/payment", json={"amount": 420}).status_code
        == 409
    )


def test_exact_limit_does_not_need_sign_off(client: TestClient):
    start(client)
    assert decide(client, payout=1000)["status"] == "decided"
    assert (
        client.post("/api/claims/CLM-1001/payment", json={"amount": 1000}).status_code
        == 200
    )


def test_over_limit_payment_needs_sign_off(client: TestClient):
    start(client)
    claim = decide(client, payout=1350)
    assert claim["status"] == "waiting_for_sign_off"

    response = client.post("/api/claims/CLM-1001/payment", json={"amount": 1350})
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "A payout over $1,000.00 needs a handler's sign-off"
    )
    assert client.get("/api/claims/CLM-1001").json()["payment"] is None


def test_sign_off_releases_payment(client: TestClient):
    start(client)
    decide(client, payout=1350)

    assert (
        client.post(
            "/api/claims/CLM-1001/sign-off", json={"handler_id": "HND-99"}
        ).status_code
        == 404
    )
    with connect() as connection:
        connection.execute(
            "UPDATE handlers SET can_approve_over_limit = 0 WHERE handler_id = 'HND-03'"
        )
    assert (
        client.post(
            "/api/claims/CLM-1001/sign-off", json={"handler_id": "HND-03"}
        ).status_code
        == 403
    )

    response = client.post(
        "/api/claims/CLM-1001/sign-off", json={"handler_id": "HND-01"}
    )
    assert response.status_code == 200
    claim = response.json()
    assert claim["status"] == "decided"
    assert claim["payment"]["amount"] == 1350
    assert claim["payment"]["signed_off_by"] == "Dana Whitfield"
    assert (
        client.post("/api/claims/CLM-1001/payment", json={"amount": 1350}).status_code
        == 409
    )


def test_sign_off_requires_held_claim(client: TestClient):
    response = client.post(
        "/api/claims/CLM-1001/sign-off", json={"handler_id": "HND-01"}
    )
    assert response.status_code == 409


@pytest.mark.parametrize("decision", ["decline", "refer"])
def test_decline_and_referral_cannot_be_paid(client: TestClient, decision: str):
    start(client)
    claim = decide(client, decision=decision, payout=0)
    assert claim["status"] == "decided"
    assert claim["payment"] is None
    assert (
        client.post("/api/claims/CLM-1001/payment", json={"amount": 1}).status_code
        == 409
    )


def test_list_handlers(client: TestClient):
    handlers = client.get("/api/handlers").json()
    assert len(handlers) == 3
    assert handlers[0]["name"] == "Dana Whitfield"
