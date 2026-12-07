# Validation: Phase 1 Scaffold

Phase 1 is done and mergeable when every item below passes. This is the roadmap's done-when: `uv run pytest` and `npm test` pass, and the frontend calls the health endpoint.

## Automated checks

Run from a clean checkout after `uv sync` and `npm install`.

| Check | Command | Pass condition |
| --- | --- | --- |
| Backend tests | `cd backend && uv run pytest` | All pass, including the health and CORS tests |
| Backend lint | `cd backend && uv run ruff check .` | No errors |
| Backend format | `cd backend && uv run ruff format --check .` | No files would change |
| Frontend tests | `cd frontend && npm test -- --run` | All pass, including loading, success, and error states of the health component |
| Frontend lint | `cd frontend && npm run lint` | No errors |
| Frontend format | `cd frontend && npx prettier --check .` | No files would change |

## Manual end-to-end check

1. Start the backend: `cd backend && uv run uvicorn app.main:app --reload`.
2. Open `http://localhost:8000/health`: returns `{"status": "ok"}`. `http://localhost:8000/docs` loads.
3. Start the frontend: `cd frontend && npm run dev`, open `http://localhost:5173`.
4. The page shows the health status "ok" from the real backend, with no CORS errors in the browser console.
5. Stop the backend and reload: the page shows an error state, not a blank screen or crash.

## Repo hygiene

- `backend/pyproject.toml` and `backend/uv.lock` are committed; `.venv/` is not.
- `frontend/package.json` and `package-lock.json` are committed; `node_modules/` is not.
- No Vite template demo content, unused assets, or stray generated `main.py` remains.
- No secrets or `.env` committed; `frontend/.env.example` is.
- CORS allows only the configured origin, not `*`.
- Root `README.md` commands work as written.

## Out of scope for validation

Database, auth, isolation, and any real toy data. Those are checked in later phases.
