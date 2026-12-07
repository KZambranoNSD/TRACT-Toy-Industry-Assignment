# Tech Stack

Chosen to be small, zero-infrastructure, and easy to defend.

## Backend

| Concern | Choice | Why |
| --- | --- | --- |
| Language | Python 3.12+ | Required by the assignment |
| Framework | FastAPI | Typed, fast to build, automatic OpenAPI spec |
| Validation | Pydantic | Request/response schemas |
| Configuration | pydantic-settings, `TRACT_` environment variables | No hardcoded config; tests override settings the same way |
| ORM | SQLAlchemy 2.x | Explicit relational model for the toy-part-supplier graph |
| Storage | SQLite | No infra; the dataset is small. Tables created on seed (no migrations) |
| Auth | Signed token (JWT, HS256 via PyJWT); passwords hashed with stdlib `hashlib.scrypt` | Simple login; one user per Finisher seeded from `finishers.csv`, no sign up or roles. PyJWT is the only auth dependency; scrypt needs none |
| Isolation | One FastAPI dependency resolves the caller's `finisher_id`; all queries are scoped through it (`app/scoping.py`), and a route-inventory test fails if a route skips it | A single choke point is easy to test and audit |

## Frontend

| Concern | Choice | Why |
| --- | --- | --- |
| Framework | React + TypeScript | Required React; types catch API shape drift |
| Build | Vite | Fast, minimal setup |
| Routing | React Router | Login, toy list, toy detail, summary |
| Data fetching | TanStack Query | Caching and invalidation after flag/unflag |
| Session | Bearer token in `sessionStorage`; cache cleared on login and logout | Survives a refresh, ends with the tab; no cookies, so no CSRF handling. Clearing the cache keeps one Finisher's data from showing to the next user |
| Styling | Plain CSS, one stylesheet | No dependency; polish is the last roadmap phase |

## Tooling

- **Python deps:** uv
- **Backend tests:** pytest + httpx (FastAPI TestClient)
- **Frontend tests:** Vitest + Testing Library
- **Lint/format:** ruff (Python), ESLint + Prettier (frontend)

## Python workflow (uv)

uv manages the interpreter, virtual environment, dependencies and command running. No manual `venv` or `pip`.

```bash
cd backend
uv init --app                      # once: creates pyproject.toml
uv add fastapi "uvicorn[standard]" sqlalchemy pydantic pydantic-settings pyjwt
uv add --dev pytest httpx ruff     # dev-only tools
uv sync                            # install exactly what uv.lock says
uv run uvicorn app.main:app --reload
uv run pytest
uv run ruff check . && uv run ruff format .
```

- `pyproject.toml` and `uv.lock` are committed; `.venv/` is not.
- Always run tools through `uv run` so they use the locked environment.
- Optional: type checking with `ty` (Astral, beta); swap for `pyright` if it proves unstable. Not part of the required checks: backend type hints are a convention (CLAUDE.md), not machine-checked. Frontend types are checked by `npm run build` (`tsc -b`).

## Layout

```
backend/    FastAPI app, models, importer, tests
frontend/   Vite + React app
data/       Source CSVs (toy_data.zip contents)
specs/      Constitution and per-phase specs
```

## Non-goals

No Docker, CI/CD, cloud deployment, caching layer, or message queue.
