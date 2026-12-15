"""Command-line entry point for the UnderCover Agent."""

import argparse
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal
from uuid import uuid4

from langchain_core.language_models import BaseChatModel

from agent.main import backend, model, run

QueueOutcome = Literal["approve", "decline", "refer", "failed"]


@dataclass(frozen=True)
class QueueResult:
    """The result printed for one claim in the queue."""

    claim_id: str
    outcome: QueueOutcome
    message: str


def work_queue(
    model_for_claim: Callable[[str], BaseChatModel] | None = None,
) -> list[QueueResult]:
    """Work every waiting claim once and continue after failures."""
    with backend() as client:
        response = client.get("/api/claims")
        response.raise_for_status()
        waiting = [
            claim["claim_id"]
            for claim in response.json()
            if claim["status"] == "waiting"
        ]

    results: list[QueueResult] = []
    shared_model = model() if model_for_claim is None else None
    for claim_id in waiting:
        try:
            llm = model_for_claim(claim_id) if model_for_claim else shared_model
            reply = run(claim_id, str(uuid4()), llm)
            with backend() as client:
                response = client.get(f"/api/claims/{claim_id}")
                response.raise_for_status()
                decision = response.json()["decision"]
            if decision not in ("approve", "decline", "refer"):
                raise ValueError("Agent finished without a decision")
            results.append(QueueResult(claim_id, decision, " ".join(reply.split())))
        except Exception as error:
            results.append(QueueResult(claim_id, "failed", str(error)))
    return results


def print_queue(results: list[QueueResult]) -> None:
    """Print one queue result per claim followed by decision totals."""
    for result in results:
        print(f"{result.claim_id}: {result.outcome} - {result.message}")
    counts = Counter(result.outcome for result in results)
    print(f"Approvals: {counts['approve']}")
    print(f"Declines: {counts['decline']}")
    print(f"Referrals: {counts['refer']}")


def main() -> None:
    """Work one named claim or every waiting claim."""
    parser = argparse.ArgumentParser(description="Work UnderCover claims")
    parser.add_argument("claim_id", nargs="?")
    arguments = parser.parse_args()
    if arguments.claim_id:
        print(run(arguments.claim_id, str(uuid4())))
    else:
        print_queue(work_queue())


if __name__ == "__main__":
    main()
