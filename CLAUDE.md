# CLAUDE.md

Child labor exposure tracker, built from the Finisher's point of view. FastAPI + SQLite backend, React + TypeScript frontend.

## Source of truth

- `specs/` holds the constitution (`mission.md`, `tech-stack.md`, `roadmap.md`) and one dated folder per phase (`requirements.md`, `plan.md`, `validation.md`). Read the active phase's spec before working.
- Spec first: no feature work without a spec. Stay inside the phase's scope; record what is left out.
- Every choice must be explainable. No new dependencies, files, or abstractions unless the spec calls for them.

## Commands

- Before running or suggesting any script or shell command, give a 1-2 sentence plain-English summary: what it does, what files or data it touches, and why it's needed. Keep it concise.
- Put that same summary in the command's `description` field, so it shows in the permission prompt. A summary only in chat text is not enough, and the field is never left empty.

## Python (`backend/`)

- Python 3.12+, managed only with uv: `uv add`, `uv sync`, `uv run ...`. Never use pip or a manual venv.
- Tests: `uv run pytest`. Lint/format: `uv run ruff check . && uv run ruff format .`.
- Type hints everywhere. SQLAlchemy 2.x style (`Mapped`, `select()`), Pydantic models for request and response schemas.
- Routers live in `app/api/`, settings in `app/config.py`. No hardcoded config values.

## Isolation (non-negotiable)

- Every query that touches Finisher data is scoped by `finisher_id` through the single FastAPI dependency. Never rely on the UI to filter.
- Any new endpoint needs a test proving one Finisher cannot read or modify another's data.

## Frontend (`frontend/`)

- Tests: `npm test -- --run`. Lint: `npm run lint`. Format: `npm run format:check`.
- API calls go through `src/api/client.ts` (base URL from `VITE_API_URL`); data fetching uses TanStack Query.

## Data

- Source CSVs live in `data/`, committed exactly as delivered in TRACT's `toy_data.zip`. Never edit them by hand; quote only small samples in docs.
- Messy data is normalized on import, per `specs/2026-12-07-data-discovery/`.

## Git

- One branch per roadmap phase: `phase-N-name`. Commit after each plan task group.
- Never push without explicit approval. Don't mark progress in `roadmap.md`.
