"""API models for the UnderCover backend."""

from typing import Literal

from pydantic import BaseModel

ClaimStatus = Literal["waiting", "in_progress", "waiting_for_sign_off", "decided"]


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
    decision: str | None
    payout: float | None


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
    decision: str | None
    payout: float | None
    section: str | None
    reason: str | None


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
