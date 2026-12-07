# Validation: Phase 7 Toy Detail

Phase 7 is done and mergeable when every item below holds. This is the roadmap's done-when: the detail page shows the full chain for any toy, including quantities.

## Definition of done

- [ ] **Full chain with quantities:** `GET /toys/{id}` returns every BOM line with its quantity, and each part's sources with factory and supplier; a dual-sourced part shows both sources.
- [ ] **Isolation over HTTP:** another Finisher's toy id (including the other record of a shared `toy_code`) and an unknown id both return 404; no token gets 401; the route guardrail passes.
- [ ] **Detail page renders the chain:** parts table with quantities and "factory -> supplier" per source, supplier summary, back link to the list; a 404 shows "Toy not found"; toy names on the list link to their detail page.
- [ ] **Real-data spot check** (skipped without `data/`): FIN-001's `TOY-0092` has 47 parts and 29 distinct suppliers; FIN-002's `TOY-0136` lists `PRT-0235` with quantity 3 and sources from SUP-002 and SUP-022.

## Automated checks

Run from a clean checkout after `uv sync` and `npm install`. Frontend commands need Node 22 (`frontend/.nvmrc`).

| Check | Command | Pass condition |
| --- | --- | --- |
| Backend tests | `cd backend && uv run pytest` | All pass |
| Backend lint | `cd backend && uv run ruff check .` | No errors |
| Backend format | `cd backend && uv run ruff format --check .` | No files would change |
| Frontend tests | `cd frontend && npm test -- --run` | All pass |
| Frontend lint | `cd frontend && npm run lint` | No errors |
| Frontend format | `cd frontend && npm run format:check` | No files would change |
| Frontend build | `cd frontend && npm run build` | Type-check and build succeed |

## Manual verification

Done by Claude in the browser (Claude in Chrome), reported with screenshots. Claude seeds the database and starts both servers first.

1. Log in as `fin-001@tract.local`; click `TOY-0092` (Comet Fort) on the toy list. The detail page shows 47 parts with quantities and a supplier summary of 29 suppliers.
2. Click the back link: the toy list returns.
3. Log out, log in as `fin-002@tract.local`, open `TOY-0136` (Saffron Kitchen): `PRT-0235` shows quantity 3 and two sources, FAC-0008 -> Keyuan Works and FAC-0104 -> Lianfa Fabrication.
4. Still as FIN-002, open FIN-001's `TOY-0092` record by its URL (`/toys/74`): the page shows "Toy not found".

## Merge criteria

- [ ] No new dependencies: `pyproject.toml`, `uv.lock`, `package.json` and `package-lock.json` unchanged.
- [ ] Root `README.md` "Use the app" section mentions the toy detail page.
- [ ] No database file or `data/` content committed; `roadmap.md` unchanged.
- [ ] PR opened from `phase-7-toy-detail` to `main`, reviewed and merged by the author. Nothing is pushed without approval.

## Out of scope for validation

Unit cost display and totals, supplier links from the detail page, flags (Phase 8), the affected-toys trace (Phase 9), search and polish (Phase 12).
