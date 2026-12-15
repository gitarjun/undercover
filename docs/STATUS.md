# Status

The claims pilot in `docs/PLAN.md` is complete.

## Running it

- `uv sync` installs the Python environment and `npm install` installs the dashboard and test dependencies.
- Add `OPENROUTER_API_KEY` to `.env`; optionally set `MODEL_NAME`, such as `openrouter/free`.
- `uv run -m backend.seed` rebuilds the SQLite database from `data/`.
- `npm run dev` starts the backend on port 8000 and the dashboard on http://localhost:5173.
- `uv run -m agent CLM-1001` works one claim through the running backend.
- `uv run -m agent` works every waiting claim in queue order and prints decision totals.

## Built

- `backend/`: SQLite database creation and seeding from UnderCover's business data, with isolated test databases.
- Read API operations: `health`, `list_claims`, `get_claim`, `get_policy` and `get_claim_history`.
- Workflow operations: `start_claim`, `record_step`, `list_steps`, `record_decision`, `pay_claim`, `list_handlers` and `sign_off_claim`.
- The backend enforces valid decisions and payouts, prevents duplicate or mismatched payments and blocks payouts over the configured limit until an authorized handler signs off.
- `agent/`: LangChain agent with five backend-backed tools. It fetches its instructions and policy wording from the API, records each streamed tool call, tool result and message, and uses a stub model in tests.
- The queue runner skips non-waiting claims, continues after an individual failure and shares a provider-safe rate-limited model across the run.
- `dashboard/`: React Router pages for the claims queue, complete claim details and read-only agent instructions, with typed API access, two-second polling, US dollar formatting and responsive light and dark brand styling. The queue shows each recorded decision beside the claim's state.
- Claim pages show live agent tool calls, collapsed tool results, model messages, decisions and payments. Authorized handlers can sign off held payouts and release payment.
- API contract tests enforce operation IDs, one-line descriptions and required inputs.
- `e2e/`: isolated backend and dashboard servers on ports 8001 and 5174.

## Checks

- `npm run check` passes: 35 Python tests, 12 dashboard tests and 8 Playwright tests, with Python and dashboard coverage above 90%.
- Browser checks pass for all three pages, the missing-claim state, light and dark styling and clean browser consoles.
- A fresh live queue run processed all 25 claims: 16 approvals, 4 declines and 5 referrals, leaving 22 decided and 3 waiting for sign-off.
- The persisted audit found no missing sections, invalid reason lengths or payout-rule violations. A browser check then signed off `CLM-1003` as Dana Whitfield and released its $3,750.00 payment.
