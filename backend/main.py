"""The UnderCover backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from backend.database import connect, decode_json, ensure_database
from backend.models import ClaimDetail, ClaimSummary, Policy, PreviousClaim


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Create the database before serving requests."""
    ensure_database()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims() -> list[ClaimSummary]:
    """List the claims queue in claim order."""
    ensure_database()
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT
                claims.claim_id,
                customers.name AS customer_name,
                claims.claim_type,
                claims.summary,
                claims.amount_claimed,
                claims.submitted_on,
                claims.status,
                decisions.decision,
                decisions.payout
            FROM claims
            JOIN customers USING (customer_id)
            LEFT JOIN decisions USING (claim_id)
            ORDER BY claims.claim_id
            """
        ).fetchall()
    return [ClaimSummary.model_validate(dict(row)) for row in rows]


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str) -> ClaimDetail:
    """Return one claim in full."""
    ensure_database()
    with connect() as connection:
        row = connection.execute(
            """
            SELECT
                claims.*,
                customers.name AS customer_name,
                decisions.decision,
                decisions.payout,
                decisions.section,
                decisions.reason
            FROM claims
            JOIN customers USING (customer_id)
            LEFT JOIN decisions USING (claim_id)
            WHERE claims.claim_id = ?
            """,
            (claim_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return ClaimDetail.model_validate(decode_json(row, "items", "documents"))


@app.get("/api/policies/{policy_id}", operation_id="get_policy")
def get_policy(policy_id: str) -> Policy:
    """Return one travel policy."""
    ensure_database()
    with connect() as connection:
        row = connection.execute(
            "SELECT * FROM policies WHERE policy_id = ?", (policy_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Policy not found")
    return Policy.model_validate(decode_json(row, "add_ons", "trip", "travelers"))


@app.get(
    "/api/customers/{customer_id}/claims",
    operation_id="get_claim_history",
)
def get_claim_history(customer_id: str) -> list[PreviousClaim]:
    """Return one customer's earlier claims."""
    ensure_database()
    with connect() as connection:
        row = connection.execute(
            "SELECT previous_claims FROM customers WHERE customer_id = ?",
            (customer_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    claims = decode_json(row, "previous_claims")["previous_claims"]
    return [PreviousClaim.model_validate(claim) for claim in claims]
