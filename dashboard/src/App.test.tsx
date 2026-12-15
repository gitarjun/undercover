import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import type { ClaimDetail, ClaimSummary, Policy, PreviousClaim } from "./api";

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

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("dashboard routes", () => {
  it("shows the claims queue", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse([summary])));
    renderPath("/");
    expect(
      await screen.findByRole("heading", { name: "Claims queue" }),
    ).toBeDefined();
    expect(screen.getByText("CLM-1001")).toBeDefined();
    expect(screen.getByText("$420.00")).toBeDefined();
    expect(screen.getByText("1 total")).toBeDefined();
  });

  it("shows a claim in full", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: string | URL | Request) => {
        const url = input instanceof Request ? input.url : input.toString();
        if (url.includes("/policies/"))
          return Promise.resolve(jsonResponse(policy));
        if (url.includes("/customers/"))
          return Promise.resolve(jsonResponse(history));
        return Promise.resolve(jsonResponse(claim));
      }),
    );
    renderPath("/claims/CLM-1001");
    expect(
      await screen.findByRole("heading", { name: "Maya Patel" }),
    ).toBeDefined();
    expect(screen.getByText("The flight home was canceled.")).toBeDefined();
    expect(screen.getByText("Cancellation notice")).toBeDefined();
    expect(screen.getByText("$3,100.00")).toBeDefined();
    expect(screen.getByText("CLM-0412")).toBeDefined();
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
