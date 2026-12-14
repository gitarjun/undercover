# Status

Phases 1 through 3 of the claims pilot in `docs/PLAN.md` are complete.

## Running it

- `npm run dev` starts the backend on port 8000 and the starter dashboard on http://localhost:5173.
- `uv run -m backend.seed` rebuilds the SQLite database from `data/`.
- `uv run -m agent CLM-1001` works one claim through the running backend.

## Built

- `backend/`: SQLite database creation and seeding from UnderCover's business data, with isolated test databases.
- Read API operations: `health`, `list_claims`, `get_claim`, `get_policy` and `get_claim_history`.
- Workflow operations: `start_claim`, `record_step`, `list_steps`, `record_decision`, `pay_claim`, `list_handlers` and `sign_off_claim`.
- The backend enforces valid decisions and payouts, prevents duplicate or mismatched payments and blocks payouts over the configured limit until an authorized handler signs off.
- `agent/`: LangChain agent with five backend-backed tools. It fetches its instructions and policy wording from the API, records each streamed tool call, tool result and message, and uses a stub model in tests.
- API contract tests enforce operation IDs, one-line descriptions and required inputs.
- `e2e/`: isolated backend and dashboard servers on ports 8001 and 5174.

## Checks

- `npm run check` passes after Phase 3.
- Live verification approved and paid `CLM-1001` for $420.00 under sections 3 and 10.
