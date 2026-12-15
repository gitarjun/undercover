import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import type {
  AgentStep,
  ClaimDetail,
  ClaimSummary,
  Handler,
  Policy,
  PreviousClaim,
} from "./api";

type FetchInput = string | URL | Request;

const summary: ClaimSummary = {
  claim_id: "CLM-1001",
  customer_name: "Maya Patel",
  claim_type: "trip_delay",
  summary: "Flight home canceled",
  amount_claimed: 420,
  submitted_on: "2026-06-24",
  status: "waiting",
  decision: null,
  payout: null,
};

const claim: ClaimDetail = {
  ...summary,
  policy_id: "POL-2001",
  customer_id: "CUS-3001",
  incident_date: "2026-06-18",
  incident_location: "Rome, Italy",
  story: "The flight home was canceled.",
  items: [
    { description: "Hotel", category: "accommodation", amount: 245 },
    { description: "Meals", category: "meals", amount: 95 },
    { description: "Taxis", category: "transport", amount: 80 },
  ],
  documents: [
    {
      name: "Cancellation notice",
      type: "carrier_report",
      content: "Canceled.",
    },
  ],
  thread_id: null,
  section: null,
  reason: null,
  payment: null,
};

const policy: Policy = {
  policy_id: "POL-2001",
  customer_id: "CUS-3001",
  plan: "premium",
  add_ons: [],
  purchased_on: "2026-04-22",
  sold_through: "Airline checkout",
  trip: {
    destination: "Rome, Italy",
    departs_on: "2026-06-10",
    returns_on: "2026-06-18",
    trip_cost: 3100,
  },
  travelers: ["Maya Patel"],
  status: "active",
};

const history: PreviousClaim[] = [
  {
    claim_id: "CLM-0412",
    filed_on: "2024-08-19",
    incident_date: "2024-08-09",
    claim_type: "baggage_delay",
    summary: "Bag arrived late",
    outcome: "approved",
    amount_paid: 140,
  },
];

const handlers: Handler[] = [
  {
    handler_id: "HND-01",
    name: "Dana Whitfield",
    role: "Senior Claims Handler",
    email: "dana.whitfield@undercover.example",
    can_approve_over_limit: true,
  },
];

const steps: AgentStep[] = [
  {
    step_id: 1,
    claim_id: "CLM-1001",
    kind: "tool_call",
    content: JSON.stringify({
      name: "get_claim",
      args: { claim_id: "CLM-1001" },
    }),
    created_at: "2026-06-24T12:00:00Z",
  },
  {
    step_id: 2,
    claim_id: "CLM-1001",
    kind: "tool_result",
    content: JSON.stringify({ name: "get_claim", content: "Claim details" }),
    created_at: "2026-06-24T12:00:01Z",
  },
  {
    step_id: 3,
    claim_id: "CLM-1001",
    kind: "message",
    content: "The claim is covered.",
    created_at: "2026-06-24T12:00:02Z",
  },
];

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function renderPath(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

function claimPageFetch(claimResponse: ClaimDetail, stepResponse = steps) {
  return vi.fn((input: FetchInput) => {
    const url = input instanceof Request ? input.url : input.toString();
    if (url.includes("/steps"))
      return Promise.resolve(jsonResponse(stepResponse));
    if (url.endsWith("/api/handlers"))
      return Promise.resolve(jsonResponse(handlers));
    if (url.includes("/policies/"))
      return Promise.resolve(jsonResponse(policy));
    if (url.includes("/customers/"))
      return Promise.resolve(jsonResponse(history));
    return Promise.resolve(jsonResponse(claimResponse));
  });
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("dashboard routes", () => {
  it("shows the claims queue", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse([
          summary,
          {
            ...summary,
            claim_id: "CLM-1002",
            status: "decided",
            decision: "approve",
            payout: 420,
          },
        ]),
      ),
    );
    renderPath("/");
    expect(
      await screen.findByRole("heading", { name: "Claims queue" }),
    ).toBeDefined();
    expect(screen.getByText("CLM-1001")).toBeDefined();
    expect(screen.getAllByText("$420.00")).toHaveLength(2);
    expect(screen.getByText("2 total")).toBeDefined();
    const decidedRow = screen.getByRole("row", { name: /CLM-1002/ });
    expect(within(decidedRow).getByText("Decided")).toBeDefined();
    expect(within(decidedRow).getByText("Approved")).toBeDefined();
  });

  it("shows a claim in full", async () => {
    vi.stubGlobal("fetch", claimPageFetch(claim));
    renderPath("/claims/CLM-1001");
    expect(
      await screen.findByRole("heading", { name: "Maya Patel" }),
    ).toBeDefined();
    expect(screen.getByText("The flight home was canceled.")).toBeDefined();
    expect(screen.getByText("Cancellation notice")).toBeDefined();
    expect(screen.getByText("$3,100.00")).toBeDefined();
    expect(screen.getByText("CLM-0412")).toBeDefined();
    expect(screen.getAllByText("get_claim")).toHaveLength(2);
    expect(screen.getByText("The claim is covered.")).toBeDefined();
  });

  it.each([
    ["approve", "Approved"],
    ["decline", "Declined"],
    ["refer", "Referred"],
  ] as const)("shows the %s decision", async (decision, expectedLabel) => {
    vi.stubGlobal(
      "fetch",
      claimPageFetch({
        ...claim,
        status: "decided",
        decision,
        payout: decision === "approve" ? 420 : 0,
        section: "Section 3",
        reason: "The policy evidence supports this outcome.",
      }),
    );
    renderPath("/claims/CLM-1001");
    expect(await screen.findByText(expectedLabel)).toBeDefined();
    expect(screen.getByText("Section 3")).toBeDefined();
  });

  it("signs off a held payment", async () => {
    const heldClaim: ClaimDetail = {
      ...claim,
      status: "waiting_for_sign_off",
      decision: "approve",
      payout: 1350,
      section: "Section 8",
      reason: "The treatment is covered.",
    };
    const paidClaim: ClaimDetail = {
      ...heldClaim,
      status: "decided",
      payment: {
        amount: 1350,
        paid_at: "2026-06-24T12:10:00Z",
        signed_off_by: "Dana Whitfield",
        signed_off_at: "2026-06-24T12:10:00Z",
      },
    };
    let currentClaim = heldClaim;
    vi.stubGlobal(
      "fetch",
      vi.fn((input: FetchInput, init?: RequestInit) => {
        const url = input instanceof Request ? input.url : input.toString();
        if (url.endsWith("/sign-off") && init?.method === "POST") {
          currentClaim = paidClaim;
          return Promise.resolve(jsonResponse(paidClaim));
        }
        if (url.includes("/steps")) return Promise.resolve(jsonResponse([]));
        if (url.endsWith("/api/handlers"))
          return Promise.resolve(jsonResponse(handlers));
        if (url.includes("/policies/"))
          return Promise.resolve(jsonResponse(policy));
        if (url.includes("/customers/"))
          return Promise.resolve(jsonResponse(history));
        return Promise.resolve(jsonResponse(currentClaim));
      }),
    );
    renderPath("/claims/CLM-1001");
    fireEvent.click(
      await screen.findByRole("button", {
        name: "Sign off and release payment",
      }),
    );
    expect(
      await screen.findByText("Signed off by Dana Whitfield"),
    ).toBeDefined();
    expect(screen.queryByRole("button", { name: /Sign off/ })).toBeNull();
  });

  it("shows a sign-off error from the backend", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: FetchInput) => {
        const url = input instanceof Request ? input.url : input.toString();
        if (url.endsWith("/sign-off")) {
          return Promise.resolve(
            jsonResponse({ detail: "Handler cannot approve this payout" }, 403),
          );
        }
        return claimPageFetch({
          ...claim,
          status: "waiting_for_sign_off",
          decision: "approve",
          payout: 1350,
          section: "Section 8",
          reason: "The treatment is covered.",
        })(input);
      }),
    );
    renderPath("/claims/CLM-1001");
    fireEvent.click(
      await screen.findByRole("button", {
        name: "Sign off and release payment",
      }),
    );
    expect(
      await screen.findByText("Handler cannot approve this payout"),
    ).toBeDefined();
  });

  it("shows a missing claim", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({}, 404)));
    renderPath("/claims/CLM-9999");
    expect(
      await screen.findByRole("heading", { name: "Claim not found" }),
    ).toBeDefined();
  });

  it("shows read-only instructions", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(new Response("Agent instructions\nPolicy wording")),
    );
    renderPath("/instructions");
    expect(await screen.findByText(/Agent instructions/)).toBeDefined();
    expect(screen.queryByRole("textbox")).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
  });
});
