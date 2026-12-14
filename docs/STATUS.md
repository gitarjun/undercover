# Status

Phase 1 of the claims pilot in `docs/PLAN.md` is complete.

## Running it

- `npm run dev` starts the backend on port 8000 and the starter dashboard on http://localhost:5173.
- `uv run -m backend.seed` rebuilds the SQLite database from `data/`.

## Built

- `backend/`: SQLite database creation and seeding from UnderCover's business data, with isolated test databases.
- Read API operations: `health`, `list_claims`, `get_claim`, `get_policy` and `get_claim_history`.
- API contract tests enforce operation IDs, one-line descriptions and required inputs.
- `e2e/`: isolated backend and dashboard servers on ports 8001 and 5174.

## Checks

- `npm run check` passes after Phase 1.
