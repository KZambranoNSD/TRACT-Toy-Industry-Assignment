# Plan: Phase 1 Scaffold

Work in order. Commit after each group.

## 1. Backend skeleton

1. `cd backend && uv init --app`; pin Python 3.12+ in `pyproject.toml`.
2. `uv add fastapi "uvicorn[standard]" sqlalchemy pydantic pydantic-settings` and `uv add --dev pytest httpx ruff`.
3. Create `app/__init__.py`, `app/main.py` (FastAPI instance, includes routers), `app/config.py` (settings: CORS origin from env, default `http://localhost:5173`).
4. Remove the `main.py` that `uv init` generates at the backend root, if present.

## 2. Health endpoint and CORS

1. `app/api/__init__.py` and `app/api/health.py`: `GET /health` returns `{"status": "ok"}`.
2. Register the router in `app/main.py`.
3. Add `CORSMiddleware` using the configured origin; allow GET and standard headers only.

## 3. Backend tests and lint

1. `tests/test_health.py`: 200 and `{"status": "ok"}`.
2. Test that a request with `Origin: http://localhost:5173` gets the CORS allow header and a disallowed origin does not.
3. Add ruff and pytest sections to `pyproject.toml`.
4. Verify `uv run pytest` and `uv run ruff check . && uv run ruff format --check .`.

## 4. Frontend skeleton

1. `npm create vite@latest frontend -- --template react-ts`.
2. `npm i react-router-dom @tanstack/react-query`.
3. `npm i -D vitest jsdom @testing-library/react @testing-library/jest-dom @testing-library/user-event prettier eslint-config-prettier`.
4. Configure Vitest (jsdom, setup file for jest-dom) in `vite.config.ts`; add `test` script.
5. Add Prettier config and `lint`, `format` scripts.
6. Remove Vite template demo assets and CSS not needed.

## 5. Frontend health call

1. `src/api/client.ts`: base URL from `VITE_API_URL` (default `http://localhost:8000`) and a small typed `getHealth()`.
2. `src/main.tsx`: wrap app in `QueryClientProvider` and `BrowserRouter`.
3. `src/App.tsx`: one route `/` rendering a `HealthStatus` component using `useQuery`; show loading, ok, and error states.
4. `frontend/.env.example` with `VITE_API_URL`.

## 6. Frontend tests

1. `HealthStatus.test.tsx` with mocked `fetch`: renders loading, then "ok"; renders an error message when the call fails.
2. Verify `npm test`, `npm run lint`, and `npm run format -- --check` (or equivalent).

## 7. Repo housekeeping

1. Extend `.gitignore`: `node_modules/`, `frontend/dist/`, `*.db`, `*.sqlite`, `*.sqlite3`.
2. Root `README.md` stub: prerequisites (uv, Node), run backend, run frontend, run tests. Note that full setup and architecture come in Phase 12.
3. Update the roadmap only if the phase wording needs correcting; do not mark progress there unless the repo already does.

## 8. Final verification and merge prep

1. Run everything in `validation.md`.
2. Review the diff: no leftover template files, no secrets, lockfiles committed.
3. Open a PR from `phase-1-scaffold` to `main`.
