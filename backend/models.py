"""API models for the UnderCover backend."""

from typing import Literal

from pydantic import BaseModel, Field

ClaimStatus = Literal["waiting", "in_progress", "waiting_for_sign_off", "decided"]
DecisionValue = Literal["approve", "decline", "refer"]


class ClaimItem(BaseModel):
    """One amount included in a claim."""

    description: str
    category: str
    amount: float


class ClaimDocument(BaseModel):
    """One document supplied with a claim."""

    name: str
    type: str
    content: str


class ClaimSummary(BaseModel):
    """One claim in the queue."""

    claim_id: str
    customer_name: str
    claim_type: str
    summary: str
    amount_claimed: float
    submitted_on: str
    status: ClaimStatus
    decision: DecisionValue | None
    payout: float | None


class Payment(BaseModel):
    """A completed claim payment."""

    amount: float
    paid_at: str
    signed_off_by: str | None
    signed_off_at: str | None


class ClaimDetail(BaseModel):
    """A complete claim and its current outcome."""

    claim_id: str
    policy_id: str
    customer_id: str
    customer_name: str
    claim_type: str
    submitted_on: str
    incident_date: str
    incident_location: str
    summary: str
    story: str
    items: list[ClaimItem]
    amount_claimed: float
    documents: list[ClaimDocument]
    status: ClaimStatus
    thread_id: str | None
    decision: DecisionValue | None
    payout: float | None
    section: str | None
    reason: str | None
    payment: Payment | None


class Trip(BaseModel):
    """The insured trip."""

    destination: str
    departs_on: str
    returns_on: str
    trip_cost: float


class Policy(BaseModel):
    """A travel insurance policy."""

    policy_id: str
    customer_id: str
    plan: str
    add_ons: list[str]
    purchased_on: str
    sold_through: str
    trip: Trip
    travelers: list[str]
    status: str


class PreviousClaim(BaseModel):
    """A claim from a customer's history."""

    claim_id: str
    filed_on: str
    incident_date: str
    claim_type: str
    summary: str
    outcome: str
    amount_paid: float


class Handler(BaseModel):
    """A claims handler who can sign off payments."""

    handler_id: str
    name: str
    role: str
    email: str
    can_approve_over_limit: bool


class StartClaimRequest(BaseModel):
    """The thread assigned to an agent run."""

    thread_id: str = Field(min_length=1)


class RecordStepRequest(BaseModel):
    """One step from an agent run."""

    kind: str = Field(min_length=1)
    content: str = Field(min_length=1)


class Step(BaseModel):
    """One recorded agent step."""

    step_id: int
    claim_id: str
    kind: str
    content: str
    created_at: str


class RecordDecisionRequest(BaseModel):
    """The agent's decision on a claim."""

    decision: DecisionValue
    payout: float = Field(ge=0)
    section: str = Field(min_length=1)
    reason: str = Field(min_length=1)


class PayClaimRequest(BaseModel):
    """The amount the agent wants to pay."""

    amount: float = Field(gt=0)


class SignOffRequest(BaseModel):
    """The handler signing off a held payment."""

    handler_id: str = Field(min_length=1)
