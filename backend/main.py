"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse

from backend.database import connect, decode_json, ensure_database
from backend.models import (
    ClaimDetail,
    ClaimSummary,
    Handler,
    PayClaimRequest,
    Payment,
    Policy,
    PreviousClaim,
    RecordDecisionRequest,
    RecordStepRequest,
    SignOffRequest,
    StartClaimRequest,
    Step,
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Create the database before serving requests."""
    ensure_database()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)
BACKEND_DIR = Path(__file__).resolve().parent
POLICY_WORDING = BACKEND_DIR.parent / "data" / "policy_wording.md"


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


def claim_detail(connection: sqlite3.Connection, claim_id: str) -> ClaimDetail:
    """Load one claim detail from an open connection."""
    row = connection.execute(
        """
        SELECT
            claims.*,
            customers.name AS customer_name,
            decisions.decision,
            decisions.payout,
            decisions.section,
            decisions.reason,
            payments.amount AS payment_amount,
            payments.paid_at,
            handlers.name AS signed_off_by,
            payments.signed_off_at
        FROM claims
        JOIN customers USING (customer_id)
        LEFT JOIN decisions USING (claim_id)
        LEFT JOIN payments USING (claim_id)
        LEFT JOIN handlers ON payments.signed_off_by = handlers.handler_id
        WHERE claims.claim_id = ?
        """,
        (claim_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Claim not found")

    result = decode_json(row, "items", "documents")
    payment_amount = result.pop("payment_amount")
    result["payment"] = (
        None
        if payment_amount is None
        else Payment(
            amount=payment_amount,
            paid_at=result.pop("paid_at"),
            signed_off_by=result.pop("signed_off_by"),
            signed_off_at=result.pop("signed_off_at"),
        )
    )
    if payment_amount is None:
        result.pop("paid_at")
        result.pop("signed_off_by")
        result.pop("signed_off_at")
    return ClaimDetail.model_validate(result)


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str) -> ClaimDetail:
    """Return one claim in full."""
    ensure_database()
    with connect() as connection:
        return claim_detail(connection, claim_id)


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


@app.get(
    "/api/instructions",
    operation_id="get_instructions",
    response_class=PlainTextResponse,
)
def get_instructions() -> str:
    """Return the agent instructions and policy wording."""
    instructions = (BACKEND_DIR / "instructions.md").read_text(encoding="utf-8")
    wording = POLICY_WORDING.read_text(encoding="utf-8")
    return f"{instructions}\n\n{wording}"


def require_claim(connection: sqlite3.Connection, claim_id: str) -> sqlite3.Row:
    """Return a claim row or raise a not-found response."""
    row = connection.execute(
        "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return row


def approval_limit(connection: sqlite3.Connection) -> float:
    """Return the configured payout approval limit."""
    row = connection.execute(
        "SELECT value FROM settings WHERE key = 'payout_approval_limit'"
    ).fetchone()
    return float(json.loads(row["value"]))


def now() -> str:
    """Return the current UTC time for persisted events."""
    return datetime.now(UTC).isoformat()


@app.get("/api/handlers", operation_id="list_handlers")
def list_handlers() -> list[Handler]:
    """List the claims handlers."""
    ensure_database()
    with connect() as connection:
        rows = connection.execute(
            "SELECT * FROM handlers ORDER BY handler_id"
        ).fetchall()
    return [Handler.model_validate(dict(row)) for row in rows]


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str, request: StartClaimRequest) -> ClaimDetail:
    """Start one waiting claim."""
    ensure_database()
    with connect() as connection:
        claim = require_claim(connection, claim_id)
        if claim["status"] != "waiting":
            raise HTTPException(status_code=409, detail="Claim is not waiting")
        connection.execute(
            """
            UPDATE claims
            SET status = 'in_progress', thread_id = ?
            WHERE claim_id = ?
            """,
            (request.thread_id, claim_id),
        )
        return claim_detail(connection, claim_id)


@app.post("/api/claims/{claim_id}/steps", operation_id="record_step")
def record_step(claim_id: str, request: RecordStepRequest) -> Step:
    """Record one step of the agent's work."""
    ensure_database()
    with connect() as connection:
        require_claim(connection, claim_id)
        cursor = connection.execute(
            """
            INSERT INTO steps (claim_id, kind, content, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (claim_id, request.kind, request.content, now()),
        )
        row = connection.execute(
            "SELECT * FROM steps WHERE step_id = ?", (cursor.lastrowid,)
        ).fetchone()
    return Step.model_validate(dict(row))


@app.get("/api/claims/{claim_id}/steps", operation_id="list_steps")
def list_steps(claim_id: str) -> list[Step]:
    """List a claim's agent steps in order."""
    ensure_database()
    with connect() as connection:
        require_claim(connection, claim_id)
        rows = connection.execute(
            "SELECT * FROM steps WHERE claim_id = ? ORDER BY step_id", (claim_id,)
        ).fetchall()
    return [Step.model_validate(dict(row)) for row in rows]


@app.post("/api/claims/{claim_id}/decision", operation_id="record_decision")
def record_decision(claim_id: str, request: RecordDecisionRequest) -> ClaimDetail:
    """Record the agent's decision on a claim."""
    ensure_database()
    with connect() as connection:
        claim = require_claim(connection, claim_id)
        if claim["status"] != "in_progress":
            raise HTTPException(status_code=409, detail="Claim is not in progress")
        if request.decision == "approve" and request.payout <= 0:
            raise HTTPException(
                status_code=422, detail="An approval needs a payout above zero"
            )
        if request.decision != "approve" and request.payout != 0:
            raise HTTPException(
                status_code=422, detail="A decline or referral needs a zero payout"
            )

        status = (
            "waiting_for_sign_off"
            if request.decision == "approve"
            and request.payout > approval_limit(connection)
            else "decided"
        )
        connection.execute(
            """
            INSERT INTO decisions (
                claim_id, decision, payout, section, reason, decided_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                claim_id,
                request.decision,
                request.payout,
                request.section,
                request.reason,
                now(),
            ),
        )
        connection.execute(
            "UPDATE claims SET status = ? WHERE claim_id = ?", (status, claim_id)
        )
        return claim_detail(connection, claim_id)


@app.post("/api/claims/{claim_id}/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, request: PayClaimRequest) -> ClaimDetail:
    """Pay an approved claim when permitted."""
    ensure_database()
    with connect() as connection:
        require_claim(connection, claim_id)
        payment = connection.execute(
            "SELECT 1 FROM payments WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        if payment is not None:
            raise HTTPException(status_code=409, detail="Claim is already paid")
        decision = connection.execute(
            "SELECT * FROM decisions WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        if decision is None or decision["decision"] != "approve":
            raise HTTPException(status_code=409, detail="Claim is not approved")
        if request.amount != decision["payout"]:
            raise HTTPException(
                status_code=422, detail="Payment must equal the approved payout"
            )
        limit = approval_limit(connection)
        if decision["payout"] > limit:
            raise HTTPException(
                status_code=403,
                detail=f"A payout over ${limit:,.2f} needs a handler's sign-off",
            )
        connection.execute(
            "INSERT INTO payments (claim_id, amount, paid_at) VALUES (?, ?, ?)",
            (claim_id, request.amount, now()),
        )
        return claim_detail(connection, claim_id)


@app.post("/api/claims/{claim_id}/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, request: SignOffRequest) -> ClaimDetail:
    """Sign off and release a held payment."""
    ensure_database()
    with connect() as connection:
        claim = require_claim(connection, claim_id)
        if claim["status"] != "waiting_for_sign_off":
            raise HTTPException(
                status_code=409, detail="Claim is not waiting for sign-off"
            )
        handler = connection.execute(
            "SELECT * FROM handlers WHERE handler_id = ?", (request.handler_id,)
        ).fetchone()
        if handler is None:
            raise HTTPException(status_code=404, detail="Handler not found")
        if not handler["can_approve_over_limit"]:
            raise HTTPException(
                status_code=403, detail="Handler cannot approve over-limit payouts"
            )
        decision = connection.execute(
            "SELECT payout FROM decisions WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        timestamp = now()
        connection.execute(
            """
            INSERT INTO payments (
                claim_id, amount, paid_at, signed_off_by, signed_off_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                claim_id,
                decision["payout"],
                timestamp,
                request.handler_id,
                timestamp,
            ),
        )
        connection.execute(
            "UPDATE claims SET status = 'decided' WHERE claim_id = ?", (claim_id,)
        )
        return claim_detail(connection, claim_id)
