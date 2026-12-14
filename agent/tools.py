"""Backend-backed tools for the UnderCover Agent."""

from typing import Any

import httpx
from langchain_core.tools import BaseTool, tool

BACKEND_URL = "http://localhost:8000"


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=10)


def response_body(response: httpx.Response) -> Any:
    """Return backend JSON, including useful errors for the model."""
    body = response.json()
    if response.is_error:
        return {"error": body["detail"], "status_code": response.status_code}
    return body


@tool
def get_claim(claim_id: str) -> dict[str, Any]:
    """Read one claim in full, including its current status and outcome."""
    with backend() as client:
        response = client.get(f"/api/claims/{claim_id}")
    return response_body(response)


@tool
def get_policy(policy_id: str) -> dict[str, Any]:
    """Read the travel policy for a claim."""
    with backend() as client:
        response = client.get(f"/api/policies/{policy_id}")
    return response_body(response)


@tool
def get_claim_history(customer_id: str) -> list[dict[str, Any]] | dict[str, Any]:
    """Read a customer's earlier claims."""
    with backend() as client:
        response = client.get(f"/api/customers/{customer_id}/claims")
    return response_body(response)


@tool
def record_decision(
    claim_id: str,
    decision: str,
    payout: float,
    section: str,
    reason: str,
) -> dict[str, Any]:
    """Record an approve, decline or refer decision on an in-progress claim."""
    with backend() as client:
        response = client.post(
            f"/api/claims/{claim_id}/decision",
            json={
                "decision": decision,
                "payout": payout,
                "section": section,
                "reason": reason,
            },
        )
    return response_body(response)


@tool
def pay_claim(claim_id: str, amount: float) -> dict[str, Any]:
    """Pay an approved claim for its exact approved payout."""
    with backend() as client:
        response = client.post(
            f"/api/claims/{claim_id}/payment", json={"amount": amount}
        )
    return response_body(response)


TOOLS: list[BaseTool] = [
    get_claim,
    get_policy,
    get_claim_history,
    record_decision,
    pay_claim,
]
