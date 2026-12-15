export type ClaimStatus =
  "waiting" | "in_progress" | "waiting_for_sign_off" | "decided";

export type Decision = "approve" | "decline" | "refer";

export interface ClaimSummary {
  claim_id: string;
  customer_name: string;
  claim_type: string;
  summary: string;
  amount_claimed: number;
  submitted_on: string;
  status: ClaimStatus;
  decision: Decision | null;
  payout: number | null;
}

export interface ClaimItem {
  description: string;
  category: string;
  amount: number;
}

export interface ClaimDocument {
  name: string;
  type: string;
  content: string;
}

export interface Payment {
  amount: number;
  paid_at: string;
  signed_off_by: string | null;
  signed_off_at: string | null;
}

export interface ClaimDetail {
  claim_id: string;
  policy_id: string;
  customer_id: string;
  customer_name: string;
  claim_type: string;
  submitted_on: string;
  incident_date: string;
  incident_location: string;
  summary: string;
  story: string;
  items: ClaimItem[];
  amount_claimed: number;
  documents: ClaimDocument[];
  status: ClaimStatus;
  thread_id: string | null;
  decision: Decision | null;
  payout: number | null;
  section: string | null;
  reason: string | null;
  payment: Payment | null;
}

export interface Trip {
  destination: string;
  departs_on: string;
  returns_on: string;
  trip_cost: number;
}

export interface Policy {
  policy_id: string;
  customer_id: string;
  plan: string;
  add_ons: string[];
  purchased_on: string;
  sold_through: string;
  trip: Trip;
  travelers: string[];
  status: string;
}

export interface PreviousClaim {
  claim_id: string;
  filed_on: string;
  incident_date: string;
  claim_type: string;
  summary: string;
  outcome: string;
  amount_paid: number;
}

export interface AgentStep {
  step_id: number;
  claim_id: string;
  kind: string;
  content: string;
  created_at: string;
}

export interface Handler {
  handler_id: string;
  name: string;
  role: string;
  email: string;
  can_approve_over_limit: boolean;
}

interface ErrorResponse {
  detail: string;
}

async function requestError(response: Response): Promise<Error> {
  const body = (await response.json()) as ErrorResponse;
  return new Error(body.detail);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (!response.ok) throw await requestError(response);
  return (await response.json()) as T;
}

export function getClaims(): Promise<ClaimSummary[]> {
  return request<ClaimSummary[]>("/api/claims");
}

export async function getClaim(claimId: string): Promise<ClaimDetail | null> {
  const response = await fetch(`/api/claims/${claimId}`);
  if (response.status === 404) return null;
  if (!response.ok) throw await requestError(response);
  return (await response.json()) as ClaimDetail;
}

export function getPolicy(policyId: string): Promise<Policy> {
  return request<Policy>(`/api/policies/${policyId}`);
}

export function getClaimHistory(customerId: string): Promise<PreviousClaim[]> {
  return request<PreviousClaim[]>(`/api/customers/${customerId}/claims`);
}

export function getSteps(claimId: string): Promise<AgentStep[]> {
  return request<AgentStep[]>(`/api/claims/${claimId}/steps`);
}

export function getHandlers(): Promise<Handler[]> {
  return request<Handler[]>("/api/handlers");
}

export function signOffClaim(
  claimId: string,
  handlerId: string,
): Promise<ClaimDetail> {
  return request<ClaimDetail>(`/api/claims/${claimId}/sign-off`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ handler_id: handlerId }),
  });
}

export async function getInstructions(): Promise<string> {
  const response = await fetch("/api/instructions");
  if (!response.ok) throw await requestError(response);
  return response.text();
}
