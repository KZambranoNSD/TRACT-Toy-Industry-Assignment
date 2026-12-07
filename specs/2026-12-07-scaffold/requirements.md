# Requirements: Phase 1 Scaffold

Roadmap phase 1. Branch: `phase-1-scaffold`.

## Goal

Stand up empty but working backend and frontend skeletons with a health endpoint, tooling, and tests, so every later phase starts from a green baseline. The frontend must call the backend's health endpoint.

## In scope

- `backend/`: uv-managed FastAPI app, `GET /health`, pytest + httpx test, ruff config.
- `frontend/`: Vite + React + TypeScript, React Router, TanStack Query, Vitest + Testing Library, ESLint + Prettier.
- A minimal frontend page that fetches `/health` and displays the status.
- Root `README.md` stub (how to run both servers and tests) and `.gitignore` additions for the frontend and SQLite files.

## Out of scope

- Database, models, SQLAlchemy setup, seed script (Phase 3).
- Auth, login screen, isolation (Phases 4-6).
- Real routes beyond a single placeholder route in React Router.
- Full README setup and architecture sections (Phase 12).
- Docker, CI/CD, deployment (see tech-stack non-goals).

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Backend layout | `backend/app/` with `main.py`, `api/` routers, `tests/` beside `app/` | Matches `uvicorn app.main:app` in tech-stack.md; leaves room for `models/` and `db.py` in Phase 3 without restructuring |
| Health route | `GET /health` returns `{"status": "ok"}` via a router in `app/api/health.py` | Establishes the router pattern later phases reuse |
| Dev wiring | CORS middleware in FastAPI; frontend calls `http://localhost:8000` directly | Chosen over a Vite proxy. The allowed origin comes from a setting, not a hardcoded string |
| API base URL | Frontend reads `VITE_API_URL`, default `http://localhost:8000` | One place to change; no hardcoded URLs in components |
| CORS origins | Allow only `http://localhost:5173` (Vite default), configurable by env var | Narrowest origin that works; never `*`, since auth headers arrive in Phase 4 |
| Test tooling | pytest + FastAPI TestClient (backend); Vitest + Testing Library with mocked fetch (frontend) | Per tech-stack.md |
| Data fetching | TanStack Query `useQuery` for health | Same pattern used for all later data |
| Lint/format | ruff (backend); ESLint + Prettier (frontend) | Per tech-stack.md |
| Type checking | Not in this phase | `ty` is optional and beta per tech-stack.md; `tsc` runs through the Vite build later |

## Context

- Repo currently has only `specs/`, `data/` (gitignored), and `.claude/` hooks. No code exists.
- Python 3.12+, managed entirely through `uv` (no manual venv or pip). `pyproject.toml` and `uv.lock` are committed.
- `.gitignore` already covers Python artifacts and `data/`. It does not yet cover `node_modules/`, frontend `dist/`, or `*.db`/`*.sqlite`.
- Guidance: mission.md "Deliberate small scope" and "Defensible choices". Keep the scaffold minimal; no speculative files.
