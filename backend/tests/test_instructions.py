"""Tests for the agent instructions endpoint."""

from fastapi.testclient import TestClient


def test_instructions_include_policy_wording(client: TestClient):
    response = client.get("/api/instructions")
    assert response.status_code == 200
    assert response.text.startswith("# UnderCover Agent instructions")
    assert "## 10. How we work out your payment" in response.text
