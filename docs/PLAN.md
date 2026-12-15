# Plan: the claims pilot

This plan delivers the pilot in `SPEC.md` in six phases. Each phase builds on the last, adds tests with the product change, leaves `npm run check` green and is committed before the next phase begins.

When complete, the backend will hold the claims queue in SQLite and enforce the handler sign-off rule. The UnderCover Agent will work claims only through the backend API and record its work step by step. The dashboard will show the queue, full claim details, live agent progress, decisions, payments and read-only instructions.

## Design

### Claim workflow

Claims use four states:

| State | Meaning |
| --- | --- |
| `waiting` | The claim is queued and has not started. |
| `in_progress` | The agent is working on the claim. |
| `waiting_for_sign_off` | The claim is approved over the payout limit and payment is held. |
| `decided` | The claim is declined, referred, paid within the limit or paid after sign-off. |

A claim moves from `waiting` to `in_progress`, then to either `decided` or `waiting_for_sign_off`. A signed-off claim moves from `waiting_for_sign_off` to `decided`.

### Persistence

- Use Python's built-in `sqlite3` without an ORM.
- Default the database path to `undercover.db`; allow `UNDERCOVER_DB` to override it.
- Create and seed the database automatically when it is missing.
- Provide `uv run -m backend.seed` to rebuild it from `data/`.
- Store claims, policies, customers, handlers, company settings, decisions, payments and agent steps.
- Read the payout approval limit from `data/company.json`; do not hard-code it.
- Never read or seed anything from `data/evals/`.

### Backend API

Every operation will have an `operation_id`, a one-line docstring and no optional inputs.

| Operation | Route | Purpose |
| --- | --- | --- |
| `health` | `GET /api/health` | Report backend health. |
| `list_claims` | `GET /api/claims` | Return the claims queue and current outcomes. |
| `get_claim` | `GET /api/claims/{claim_id}` | Return a complete claim and its workflow data. |
| `get_policy` | `GET /api/policies/{policy_id}` | Return one policy. |
| `get_claim_history` | `GET /api/customers/{customer_id}/claims` | Return the customer's earlier claims. |
| `get_instructions` | `GET /api/instructions` | Return agent instructions followed by policy wording. |
| `list_handlers` | `GET /api/handlers` | Return claims handlers. |
| `start_claim` | `POST /api/claims/{claim_id}/start` | Start one waiting claim with a thread ID. |
| `record_step` | `POST /api/claims/{claim_id}/steps` | Record one agent step. |
| `list_steps` | `GET /api/claims/{claim_id}/steps` | Return agent steps in order. |
| `record_decision` | `POST /api/claims/{claim_id}/decision` | Record an approval, decline or referral. |
| `pay_claim` | `POST /api/claims/{claim_id}/payment` | Pay the approved amount when permitted. |
| `sign_off_claim` | `POST /api/claims/{claim_id}/sign-off` | Sign off and release a held payment. |

The backend, rather than the agent or dashboard, will enforce valid state transitions, decision values, payout amounts, duplicate-payment prevention and handler authorization.

### Agent

- Use LangChain's `create_agent` with OpenRouter.
- Use `openai/gpt-6-luna` with low reasoning effort by default and honor `MODEL_NAME` when set.
- Expose one entry point, `run(claim_id, thread_id)`.
- Give the model exactly five backend-backed tools: `get_claim`, `get_policy`, `get_claim_history`, `record_decision` and `pay_claim`.
- Fetch the system prompt from `get_instructions`; do not read claims, policy wording or instructions from disk.
- Record every tool call, tool result and model message through the backend as it happens.
- Use stub models in automated tests; automated tests never call a real model.

### Dashboard

- Use React Router for the queue (`/`), claim details (`/claims/:claimId`) and instructions (`/instructions`).
- Use a strict TypeScript API client with no `any`.
- Refresh the queue and active claim pages every two seconds so handlers see progress without reloading.
- Apply the fonts, colors, surfaces and plain business language from `BRAND.md` in light and dark mode.
- Format all money as US dollars.

## Phase 1: Claims database and read API

Build database creation and seeding, then add the read operations needed to inspect claims, policies and claim history. Establish isolated backend and end-to-end test databases.

- [x] `uv run -m backend.seed` prints that it seeded 25 claims, 50 policies, 49 customers and 3 handlers into `undercover.db`.
- [x] Deleting the development database and starting the backend recreates and seeds it automatically.
- [x] `curl -s localhost:8000/api/claims` returns 25 claims in ID order, all with status `waiting`; the first is `CLM-1001` for Maya Patel with amount claimed `420.0`.
- [x] `curl -s localhost:8000/api/claims/CLM-1001` returns its story, three items, four documents, status `waiting` and no decision.
- [x] `curl -s localhost:8000/api/policies/POL-2001` returns the Premium plan, no add-ons and a Rome trip ending on 2026-06-18.
- [x] `curl -s localhost:8000/api/customers/CUS-3001/claims` returns earlier claim `CLM-0412` without email, phone, address or date of birth.
- [x] Unknown claim, policy and customer IDs each return 404.
- [x] A pytest OpenAPI test confirms every operation has an `operation_id` and one-line description, and every parameter and request-body property is required.
- [x] Pytest uses a temporary database and leaves the development database unchanged.
- [x] `rg "evals" backend agent dashboard/src` finds no access to the held-out decisions.
- [x] Playwright can run its own backend and dashboard against a fresh isolated database while `npm run dev` is also running.
- [x] `npm run check` passes.

## Phase 2: Decisions, payments and sign-off

Add the claim workflow, step recording, decisions, payments, handler listing and sign-off operations. Include decision, payment, thread and sign-off data in claim responses.

- [x] Starting `CLM-1001` returns status `in_progress`; starting it again returns 409.
- [x] Recording two steps and listing them returns both in insertion order with timestamps.
- [x] Recording a decision on a claim that is not in progress returns 409.
- [x] An invalid decision, approval with zero payout, decline or referral with nonzero payout, empty section or empty reason returns 422.
- [x] Approving a claim for $420.00 returns status `decided`; paying $420.00 succeeds and a second payment returns 409.
- [x] Paying an amount different from the approved payout returns 422 and records nothing.
- [x] An approval of exactly $1,000.00 can be paid without sign-off.
- [x] An approval of $1,350.00 returns `waiting_for_sign_off`; attempting payment returns 403 with a handler sign-off message and records no payment.
- [x] Signing off with an unknown handler returns 404, an unauthorized handler returns 403 and a claim not waiting for sign-off returns 409.
- [x] Signing off with an authorized handler releases the exact approved payment and moves the claim to `decided`.
- [x] Declined and referred claims finish as `decided`, and attempts to pay them return 409.
- [x] `curl -s localhost:8000/api/handlers` returns all three handlers.
- [x] Pytest covers every workflow rule and expected 403, 404, 409 and 422 response.
- [x] `rg "1000" backend -g '*.py'` finds no production hard-coding of the approval limit.
- [x] The OpenAPI contract test passes with all new operations.
- [x] `npm run check` passes.

## Phase 3: UnderCover Agent

Write the agent instructions, serve them with the policy wording and build the backend-backed LangChain agent. Add the command for working one claim.

- [x] `curl -s localhost:8000/api/instructions` returns the instructions followed by the policy wording, including section 10 on working out payment.
- [x] A test confirms that the agent tools are exactly `get_claim`, `get_policy`, `get_claim_history`, `record_decision` and `pay_claim`, named after their backend operations.
- [x] A stub-model test confirms the system prompt is fetched from `get_instructions`.
- [x] A stub-model approval within the limit reads the claim, policy and history; records the decision; pays the claim; and records tool calls, tool results and the final message in order.
- [x] A stub-model approval over the limit receives the backend's sign-off refusal, finishes normally and leaves the claim unpaid in `waiting_for_sign_off`.
- [x] Stub-model decline and referral runs finish as `decided` with no payment.
- [x] `rg "data/" agent` finds no direct data access.
- [x] Live: on a freshly seeded database, `uv run -m agent CLM-1001` prints a two- or three-sentence explanation.
- [x] Live: `GET /api/claims/CLM-1001` then shows the decision, payout, relevant policy section, reason, thread ID and payment.
- [x] Live: `GET /api/claims/CLM-1001/steps` shows the five tool calls and results plus the final model message.
- [x] `npm run check` passes.

## Phase 4: Queue, claim and instructions pages

Replace the starter dashboard with the three pilot pages and shared navigation. Add typed API access, polling and brand styling.

- [x] Vitest covers the queue, claim details, instructions and money formatting using stubbed fetch responses.
- [x] Playwright confirms the queue lists all 25 claims and clicking `CLM-1001` opens its claim page.
- [x] Browser check at `/` shows status counts and each claim's ID, customer, type, summary, amount, submitted date and status in ID order.
- [x] Browser check at `/claims/CLM-1002` shows the story, six items totaling $1,150.00, three documents, policy details, trip details and earlier claims.
- [x] Browser check at `/instructions` shows the instructions and policy wording without a text box, input or edit button.
- [x] Browser check at `/claims/CLM-9999` shows `Claim not found`.
- [x] Browser evaluation confirms Instrument Sans for body text, Instrument Serif for the accent and JetBrains Mono for IDs and amounts.
- [x] Browser evaluation confirms page backgrounds `#F0F4F5` in light mode and `#04232E` in dark mode.
- [x] Light and dark screenshots show rounded panels without outlines, one-edge borders, top-page rules or heavy gradients.
- [x] Browser console checks show no unexpected errors on the queue, claim and instructions pages.
- [x] `npm run check` passes.

## Phase 5: Live agent progress and handler sign-off

Add the agent's step timeline, decision and payment panel, sign-off form and two-second live refresh to the claim page.

- [x] Vitest covers the step list, polling with fake timers, all decision states, successful sign-off and backend error display.
- [x] Playwright starts a claim and records steps through the API; the open claim page updates to `In progress` and shows each step without reloading.
- [x] Playwright records an approval and payment; the page updates to `Decided`, `Approved` and the paid amount without reloading.
- [x] Playwright creates a held $1,350.00 payout; the page shows `Waiting for sign-off`, then an authorized handler can sign off and release the payment.
- [x] Tool calls show tool names and inputs, tool results are collapsed but expandable, and model messages appear in full.
- [x] Browser evaluation confirms state and decision labels use the assigned brand colors.
- [x] Live: with a claim page open, running `uv run -m agent CLM-1001` shows steps appearing during the run and the completed decision afterward.
- [x] `npm run check` passes.

## Phase 6: Work the full queue and hand over

Make the no-argument agent command process every waiting claim in queue order. Continue after an individual claim fails, print one result per claim and finish with decision totals. Recreate `docs/STATUS.md` with the completed product and operating instructions.

- [ ] A stub-model test confirms the queue runner works each waiting claim once, skips non-waiting claims and continues after a failed claim.
- [ ] `uv run -m agent CLM-1001` continues to work one named claim.
- [ ] Live: on a freshly seeded database, `uv run -m agent` processes all 25 claims and prints 25 result lines followed by approval, decline and referral counts.
- [ ] Live: `GET /api/claims` shows no claim left in `waiting` or `in_progress`.
- [ ] Every decision includes a policy section and a reason of two or three sentences.
- [ ] Every approval over the configured limit is `waiting_for_sign_off` with no payment.
- [ ] Every other approval is paid exactly its approved payout; declines and referrals have zero payout and no payment.
- [ ] Browser check confirms the queue counts match the completed run and an authorized handler can sign off one held claim.
- [ ] `docs/STATUS.md` describes what is built and gives the commands to install, seed, run the app, work one claim and work the queue.
- [ ] The final `npm run check` passes, including Python and TypeScript formatting, linting, type checks, unit tests, coverage and Playwright.

## Out of scope

- Scoring decisions against `data/evals/`.
- Using the claims manual.
- Sign-in or user permissions.
- Real payments.
- Customer messages.
- Starting the agent from the dashboard.
