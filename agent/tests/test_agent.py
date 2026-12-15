from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage

from agent import __main__ as agent_cli
from agent import main
from agent import tools as agent_tools
from agent.tools import TOOLS
from backend.database import connect, seed_database
from backend.main import app


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch, tmp_path) -> Iterator[TestClient]:
    """Connect the agent to a fresh in-process backend."""
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "undercover.db"))
    seed_database()

    def client() -> TestClient:
        return TestClient(app)

    monkeypatch.setattr(main, "backend", client)
    monkeypatch.setattr(agent_tools, "backend", client)
    monkeypatch.setattr(agent_cli, "backend", client)
    with TestClient(app) as test_client:
        yield test_client


def tool_call(name: str, arguments: dict, call_id: str) -> AIMessage:
    """Build one scripted model tool call."""
    return AIMessage(
        content="",
        tool_calls=[{"name": name, "args": arguments, "id": call_id}],
    )


def approval_replies(payout: float = 420) -> list[AIMessage]:
    """Return a complete scripted approval conversation."""
    return [
        tool_call("get_claim", {"claim_id": "CLM-1001"}, "1"),
        tool_call("get_policy", {"policy_id": "POL-2001"}, "2"),
        tool_call("get_claim_history", {"customer_id": "CUS-3001"}, "3"),
        tool_call(
            "record_decision",
            {
                "claim_id": "CLM-1001",
                "decision": "approve",
                "payout": payout,
                "section": "Section 3: Trip Delay",
                "reason": (
                    "The covered carrier delay exceeded the waiting period. "
                    "The documented expenses are eligible under section 3."
                ),
            },
            "4",
        ),
        tool_call("pay_claim", {"claim_id": "CLM-1001", "amount": payout}, "5"),
        AIMessage(
            content=(
                "Approved under section 3 because the covered delay exceeded the "
                "waiting period. The eligible documented expenses total the approved "
                "payout."
            )
        ),
    ]


def decision_replies(decision: str) -> list[AIMessage]:
    """Return a short scripted decline or referral conversation."""
    return [
        tool_call("get_claim", {"claim_id": "CLM-1001"}, "1"),
        tool_call("get_policy", {"policy_id": "POL-2001"}, "2"),
        tool_call("get_claim_history", {"customer_id": "CUS-3001"}, "3"),
        tool_call(
            "record_decision",
            {
                "claim_id": "CLM-1001",
                "decision": decision,
                "payout": 0,
                "section": "Section 3: Trip Delay",
                "reason": (
                    "The policy evidence requires this outcome. No payment is due."
                ),
            },
            "4",
        ),
        AIMessage(
            content=f"The claim is {decision} under section 3. No payment is due."
        ),
    ]


def queue_replies(claim_id: str, decision: str) -> list[AIMessage]:
    """Return a short scripted queue decision for one claim."""
    payout = 10 if decision == "approve" else 0
    replies = [
        tool_call(
            "record_decision",
            {
                "claim_id": claim_id,
                "decision": decision,
                "payout": payout,
                "section": "Section 1",
                "reason": "The evidence supports this decision. The policy applies.",
            },
            f"{claim_id}-decision",
        )
    ]
    if decision == "approve":
        replies.append(
            tool_call(
                "pay_claim",
                {"claim_id": claim_id, "amount": payout},
                f"{claim_id}-payment",
            )
        )
    replies.append(AIMessage(content=f"{decision.title()} under Section 1."))
    return replies


def test_tools_match_backend_operations():
    assert [tool.name for tool in TOOLS] == [
        "get_claim",
        "get_policy",
        "get_claim_history",
        "record_decision",
        "pay_claim",
    ]


def test_run_uses_backend_instructions(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
):
    captured: dict[str, str] = {}

    class StubAgent:
        def stream(self, inputs, config, stream_mode):
            assert config["configurable"]["thread_id"] == "thread-1"
            assert stream_mode == "values"
            messages = [
                HumanMessage(content=inputs["messages"][0]["content"]),
                AIMessage(content="Done."),
            ]
            return iter([{"messages": messages}])

    def create_stub_agent(llm, tools, system_prompt):
        captured["system_prompt"] = system_prompt
        return StubAgent()

    monkeypatch.setattr(main, "create_agent", create_stub_agent)
    main.run("CLM-1001", "thread-1", StubModel(messages=iter([])))
    assert captured["system_prompt"] == api.get("/api/instructions").text


def test_approval_within_limit(api: TestClient):
    reply = main.run(
        "CLM-1001",
        "thread-1",
        StubModel(messages=iter(approval_replies())),
    )
    assert reply.startswith("Approved under section 3")
    claim = api.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "decided"
    assert claim["decision"] == "approve"
    assert claim["payout"] == 420
    assert claim["payment"]["amount"] == 420
    assert claim["thread_id"] == "thread-1"

    steps = api.get("/api/claims/CLM-1001/steps").json()
    assert [step["kind"] for step in steps] == [
        "tool_call",
        "tool_result",
        "tool_call",
        "tool_result",
        "tool_call",
        "tool_result",
        "tool_call",
        "tool_result",
        "tool_call",
        "tool_result",
        "message",
    ]


def test_approval_over_limit_returns_refusal_to_model(api: TestClient):
    main.run(
        "CLM-1001",
        "thread-2",
        StubModel(messages=iter(approval_replies(1350))),
    )
    claim = api.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "waiting_for_sign_off"
    assert claim["payment"] is None
    steps = api.get("/api/claims/CLM-1001/steps").json()
    payment_result = steps[-2]["content"]
    assert "sign-off" in payment_result


@pytest.mark.parametrize("decision", ["decline", "refer"])
def test_non_approval_decisions(api: TestClient, decision: str):
    main.run(
        "CLM-1001",
        "thread-3",
        StubModel(messages=iter(decision_replies(decision))),
    )
    claim = api.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "decided"
    assert claim["decision"] == decision
    assert claim["payment"] is None


def test_model_name(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    default_model = main.model()
    assert default_model.model_name == "openai/gpt-6-luna"
    assert default_model.rate_limiter is not None
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"


def test_queue_runner_skips_completed_and_continues_after_failure(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
):
    with connect() as connection:
        connection.execute("UPDATE claims SET status = 'decided'")
        connection.execute(
            "UPDATE claims SET status = 'waiting' WHERE claim_id IN (?, ?, ?)",
            ("CLM-1001", "CLM-1002", "CLM-1003"),
        )

    requested: list[str] = []

    def model_for_claim(claim_id: str) -> StubModel:
        requested.append(claim_id)
        if claim_id == "CLM-1002":
            raise RuntimeError("Model unavailable")
        decision = "approve" if claim_id == "CLM-1001" else "refer"
        return StubModel(messages=iter(queue_replies(claim_id, decision)))

    results = agent_cli.work_queue(model_for_claim)

    assert requested == ["CLM-1001", "CLM-1002", "CLM-1003"]
    assert [result.outcome for result in results] == ["approve", "failed", "refer"]
    assert api.get("/api/claims/CLM-1001").json()["payment"]["amount"] == 10
    assert api.get("/api/claims/CLM-1002").json()["status"] == "waiting"
    assert api.get("/api/claims/CLM-1003").json()["decision"] == "refer"


def test_cli_still_works_one_named_claim(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    calls: list[str] = []

    def run_claim(claim_id: str, thread_id: str) -> str:
        calls.append(claim_id)
        assert thread_id
        return "Claim complete"

    monkeypatch.setattr(agent_cli, "run", run_claim)
    monkeypatch.setattr("sys.argv", ["agent", "CLM-1001"])
    agent_cli.main()

    assert calls == ["CLM-1001"]
    assert capsys.readouterr().out == "Claim complete\n"


def test_cli_prints_queue_results_and_totals(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    results = [
        agent_cli.QueueResult("CLM-1001", "approve", "Approved."),
        agent_cli.QueueResult("CLM-1002", "decline", "Declined."),
        agent_cli.QueueResult("CLM-1003", "refer", "Referred."),
    ]
    monkeypatch.setattr(agent_cli, "work_queue", lambda: results)
    monkeypatch.setattr("sys.argv", ["agent"])
    agent_cli.main()

    output = capsys.readouterr().out.splitlines()
    assert output == [
        "CLM-1001: approve - Approved.",
        "CLM-1002: decline - Declined.",
        "CLM-1003: refer - Referred.",
        "Approvals: 1",
        "Declines: 1",
        "Referrals: 1",
    ]
