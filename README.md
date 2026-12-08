# FairToy – Child Labor Exposure Tracker

> **TRACT-Toy-Industry-Assignment**: a working slice of a toy-industry supply chain platform, modelling retailers, finishers, suppliers and basic-materials companies. Spec-driven take-home for TRACT.

## Table of Contents

- [Overview](#overview)
- [The Industry](#the-industry)
- [The Company](#the-company)
- [The Task](#the-task)
- [Authentication](#authentication)
- [Out of Scope](#out-of-scope)
- [Technology](#technology)
- [The Data](#the-data)
- [Getting Started](#getting-started)
- [Architecture and Decisions](#architecture-and-decisions)

## Overview

In this assignment we will build a working slice of a real product.

## The Industry

The toy industry has four types of companies:

| Company type | Role |
| --- | --- |
| **Retailers** | Sell toys to the public |
| **Finishers** | Build packaged, finished toys for retailers |
| **Suppliers** | Contract manufacturers that produce toy parts across multiple factories |
| **Basic Materials** | Extract and sell raw materials to suppliers |

> Retailers won't sell toys produced using child labor. If a Finisher's supplier is found to use child labor, the Finisher halts all orders from that supplier until the affected toys are recalled.

## The Company

Our company, **FairToy**, is building a SaaS platform for Finishers to input their suppliers, parts, and toys, flag a supplier for child labor, and see which toys are affected.

## The Task

Build a working application that lets a Finisher understand and act on child labor exposure across their product line. At minimum, a Finisher should be able to:

- [x] See their toys and the relation between toys, parts, and suppliers
- [x] Flag a supplier as using child labor
- [x] See which toys are affected, traceable from the toy back through the parts to the flagged supplier

Beyond the minimum, you may build additional functionality that might be useful to a Finisher.

## Authentication

A user belongs to one Finisher and must only see and act on that Finisher's data. Seed one or more users per Finisher from `finishers.csv`.

- No sign up, password reset, roles, or third-party identity providers are required.
- Any session or token approach is fine.
- We will assess that **the API enforces data isolation**, not the sophistication of the login flow.

## Out of Scope

Not assessed:

- Deployment and infrastructure
- Real-time updates, websockets, streaming
- Alerting, email, notifications

## Technology

- **Backend:** APIs in Python
- **Frontend:** React
- Everything else (framework, storage, libraries, project structure) is your choice.

Project will be developed following the **spec-driven development** framework and practices.

## The Data

We will be using the data provided by TRACT `toy_data.zip` which contains six CSV files, shaped to model an export from a customer's systems: messy, flat, and potentially redundant.

| File | Contents |
| --- | --- |
| `finishers.csv` | FairToy's customers |
| `suppliers.csv` | Contract manufacturers |
| `factories.csv` | Supplier sites |
| `parts.csv` | Parts, and where each one is manufactured |
| `toys.csv` | Finished toys |
| `bill_of_materials.csv` | Which parts go into which toys, and in what quantity |

We're free to transform, normalize, or restructure this data however we see fit, and to decide some of it isn't relevant.

## Getting Started

> Work in progress: the scaffold and data import exist so far. A full setup walkthrough arrives in roadmap phase 12.

### Prerequisites

- [uv](https://docs.astral.sh/uv/) (manages Python 3.12+ and backend dependencies)
- Node 22 (the version in `frontend/.nvmrc`; with nvm, run `nvm use` inside `frontend/`)

### Seed the database

Unzip `toy_data.zip` into `data/` at the repo root (it is gitignored), then:

```bash
cd backend
uv sync
uv run python -m app.seed
```

This creates `backend/tract.db` and prints a row count per table. Re-running it drops and reloads everything, giving the same counts. **A reseed also removes every supplier flag and recall status**: it reports how many flags it removed, e.g. `Removed 1 flag`. If any row breaks an import rule, it stops with the file, line and rule, and leaves the database unchanged. Override the paths with `TRACT_DATA_DIR` and `TRACT_DATABASE_URL`. How the data is cleaned is documented in `specs/2026-12-07-data-discovery/`.

### Run the backend

```bash
cd backend
uv run uvicorn app.main:app --reload
```

The API runs at http://localhost:8000. Check http://localhost:8000/health, and see the API docs at http://localhost:8000/docs.

The allowed frontend origin defaults to `http://localhost:5173`; override it with the `TRACT_CORS_ORIGIN` environment variable.

### Log in (dev users)

The seed creates one user per Finisher: `<finisher_id in lowercase>@tract.local`, e.g. `fin-001@tract.local` for FIN-001. All of them share the seed password, `fairtoy-dev` by default. Passwords are stored only as scrypt hashes.

```bash
TOKEN=$(curl -s -X POST localhost:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"fin-001@tract.local","password":"fairtoy-dev"}' | jq -r .access_token)
curl -s localhost:8000/auth/me -H "Authorization: Bearer $TOKEN"
curl -s -X PUT localhost:8000/suppliers/SUP-004/flag -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"note":"Audit found minors"}'
```

`PUT /suppliers/{id}/flag` answers 404 for a supplier outside your toys' chain, the same as for an unknown one. `GET /affected-toys` then lists your toys that reach a flagged supplier, each with every path (part, factory, supplier):

```bash
curl -s localhost:8000/affected-toys -H "Authorization: Bearer $TOKEN"
```

Set an affected toy's recall status (`orders_halted`, `recall_in_progress` or `recalled`), or unflag a supplier. Both answer 404 for anything outside your own data, and unflagging also clears the status of toys no longer affected:

```bash
curl -s -X PUT localhost:8000/affected-toys/<toy id>/status -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"status":"recall_in_progress"}'
curl -s -X DELETE localhost:8000/suppliers/SUP-004/flag -H "Authorization: Bearer $TOKEN"
```

`GET /exposure-summary` gives the same numbers as the Summary page, counted from the affected toys above:

```bash
curl -s localhost:8000/exposure-summary -H "Authorization: Bearer $TOKEN"
```

Tokens are signed JWTs (HS256) valid for 60 minutes. Anywhere other than your own machine, set these before seeding and starting the API:

| Variable | Purpose | Default |
| --- | --- | --- |
| `TRACT_SEED_PASSWORD` | Password given to every seeded user | `fairtoy-dev` |
| `TRACT_JWT_SECRET` | Key that signs tokens; use 32+ random bytes | A dev-only placeholder |
| `TRACT_TOKEN_TTL_MINUTES` | Token lifetime | `60` |

Changing the seed password needs a reseed; changing the JWT secret invalidates existing tokens.

### Run the frontend

```bash
cd frontend
nvm use
npm install
npm run dev
```

The app runs at http://localhost:5173. To point it at a different API, copy `.env.example` to `.env` and set `VITE_API_URL`.

### Use the app

1. Open http://localhost:5173 and log in with a dev user, e.g. `fin-001@tract.local` / `fairtoy-dev`.
2. **Toys** lists your Finisher's toys: code, name, retail price and units per year. You only ever see your own Finisher's toys; the API enforces this, not the page.
3. Click a toy's name for its **detail page**: every part with its quantity, where each part is made (factory, city, country) and for which supplier. A part made by two suppliers shows both. Below that, the suppliers this toy depends on, with how many of its parts each one supplies. Another Finisher's toy shows "Toy not found", even by direct URL.
4. **Suppliers** lists the suppliers that make parts for your toys. Check **Show all suppliers** to see every supplier; those not used in your toys are marked "Not in your toys".
5. **Flag a supplier** found to use child labor: on **Suppliers**, click **Flag** on its row, add an optional note (up to 500 characters) and click **Confirm**. The row then shows "Flagged" with the date, who flagged it and the note, and the toy detail pages mark that supplier "Flagged" too. Flags belong to your Finisher: another Finisher using the same supplier does not see your flag and can flag it separately. You can only flag suppliers used in your toys, so suppliers marked "Not in your toys" have no Flag button. Flagging again keeps the first flag; to change the note, unflag and flag again. A reseed removes all flags.
6. **Affected toys** (in the header, or click a "Flagged" badge on Suppliers) lists your toys that use a part made for a supplier you flagged. Each toy shows every path back to that supplier: the part and how many go into the toy, the factory that makes it (city, country), and the flagged supplier. Click a toy's name for its full detail page. A part made for two suppliers counts as affected if either of them is flagged, because the data does not say which supplier made which units; the path then names the other supplier, e.g. "Also made for Keyuan Works (not flagged)". Only your own Finisher's flags and toys appear, and the page updates as soon as you flag a supplier.
7. **Track each affected toy** with the **Status** dropdown on Affected toys. A newly affected toy starts at **Orders halted** (you have stopped ordering from the flagged supplier); move it to **Recall in progress** while retailers return it, then **Recalled**. The change saves at once and shows who made it and when. Any status can be picked at any time, so a mistake can be undone. A toy hit by two flagged suppliers has one status.
8. **Unflag a supplier** with **Unflag** next to its "Flagged" badge on Suppliers, then **Confirm**. Its toys drop off Affected toys, and any toy no longer affected by one of your flags loses its status; flagging again starts it at Orders halted. A toy still affected through another flagged supplier keeps its status.
9. **Summary** (in the header) shows your exposure at a glance, each number out of your total: **toys affected**, **parts affected** (distinct parts on the paths to a flagged supplier; a part in several affected toys counts once) and **suppliers flagged** (out of the suppliers used in your toys). Below them, how many affected toys are Orders halted, Recall in progress and Recalled. The numbers are counted from the same data as Affected toys, so the two always agree; click any number to open Affected toys. The page updates as soon as you flag, unflag or change a status.
10. **Log out** in the header ends the session. The login is kept for the browser tab (`sessionStorage`): it survives a refresh and ends when the tab closes. When the token expires (after 60 minutes), the next request sends you back to the login page.

### Tests and checks

```bash
cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .
cd frontend && npm test -- --run && npm run lint && npm run format:check && npm run build
```

## Architecture and Decisions

_TBD: data model, API design, isolation approach, and scope trade-offs will be documented here._
