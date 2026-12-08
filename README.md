# FairToy – Child Labor Exposure Tracker

A Finisher sees its toys down to the parts and suppliers, flags a supplier found to use child labor, and traces every affected toy back to it. FastAPI and SQLite backend, React and TypeScript frontend.

**Full documentation:** [docs/PROJECT.md](docs/PROJECT.md) covers the assignment, the data and how it is cleaned, a walkthrough of every page, the API, the architecture and isolation approach, decisions and trade-offs, and what was left out. Each phase's spec is in [`specs/`](specs/).

## Run it

You need [uv](https://docs.astral.sh/uv/) (it installs Python 3.12+) and Node 22 (with [nvm](https://github.com/nvm-sh/nvm), `nvm install` reads `frontend/.nvmrc`). The data is included in `data/`.

```bash
git clone https://github.com/KZambranoNSD/TRACT-Toy-Industry-Assignment.git
cd TRACT-Toy-Industry-Assignment
```

**Terminal 1, the API** (http://localhost:8000):

```bash
cd backend
uv sync
uv run python -m app.seed
uv run uvicorn app.main:app --reload
```

**Terminal 2, the app** (http://localhost:5173):

```bash
cd frontend
nvm install
npm install
npm run dev
```

Open http://localhost:5173 and log in as `fin-001@tract.local` with the password `fairtoy-dev`. Each Finisher has a user, `fin-002@tract.local` through `fin-008@tract.local`, with the same password.

Port 8000 or 5173 taken? See [Running on other ports](docs/PROJECT.md#running-on-other-ports).

## Tests and checks

From the repo root:

```bash
(cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .)
(cd frontend && npm test -- --run && npm run lint && npm run format:check && npm run build)
```
