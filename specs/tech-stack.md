# Tech Stack

Chosen to be small, zero-infrastructure, and easy to defend.

## Backend

| Concern | Choice | Why |
| --- | --- | --- |
| Language | Python 3.12+ | Required by the assignment |
| Framework | FastAPI | Typed, fast to build, automatic OpenAPI spec |
| Validation | Pydantic | Request/response schemas |
| ORM | SQLAlchemy 2.x | Explicit relational model for the toy-part-supplier graph |
| Storage | SQLite | No infra; the dataset is small. Tables created on seed (no migrations) |
| Auth | Signed token (JWT) | Simple login; users seeded from `finishers.csv`, no sign up or roles |
| Isolation | One FastAPI dependency resolves the caller's `finisher_id`; all queries are scoped through it | A single choke point is easy to test and audit |

## Frontend

| Concern | Choice | Why |
| --- | --- | --- |
| Framework | React + TypeScript | Required React; types catch API shape drift |
| Build | Vite | Fast, minimal setup |
| Routing | React Router | Login, toy list, toy detail, summary |
| Data fetching | TanStack Query | Caching and invalidation after flag/unflag |

## Tooling

- **Python deps:** uv
- **Backend tests:** pytest + httpx (FastAPI TestClient)
- **Frontend tests:** Vitest + Testing Library
- **Lint/format:** ruff (Python), ESLint + Prettier (frontend)

## Layout

```
backend/    FastAPI app, models, importer, tests
frontend/   Vite + React app
data/       Source CSVs (toy_data.zip contents)
specs/      Constitution and per-phase specs
```

## Non-goals

No Docker, CI/CD, cloud deployment, caching layer, or message queue.
