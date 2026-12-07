# Validation: Phase 6 Toy List

Phase 6 is done and mergeable when every item below holds. This is the roadmap's done-when: a logged-in user sees only their Finisher's toys.

## Definition of done

- [ ] **Toys isolated over HTTP:** with the fixtures, FIN-001 gets only its `TOY-0001` record from `GET /toys` and FIN-002 only its two records; no token gets 401.
- [ ] **Suppliers and toggle isolated:** `GET /suppliers` returns only the caller's chain (FIN-001 does not get SUP-004); `GET /suppliers?all=true` returns all four suppliers with `in_my_chain` true only for the caller's own chain; no token gets 401.
- [ ] **Frontend auth flow:** a successful login lands on the toy list; a bad login shows an error; `/toys` without a token redirects to `/login`; a 401 from the API logs out and shows "Session expired"; Log out clears the token and the cached data.
- [ ] **Pages render data:** the toy table shows code, name, price formatted from cents (`$12.27`) and units per year; on the suppliers page, checking "Show all suppliers" adds the suppliers outside the chain, each marked "Not in your toys".
- [ ] The route guardrail test passes with the two new endpoints.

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

Done by the user in the browser. Claude seeds the database, starts both servers and hands over these steps.

1. Open http://localhost:5173. You land on the login page.
2. Log in as `fin-001@tract.local` / `fairtoy-dev`. The toy list shows 36 toys with prices like `$12.27`, and the header shows `fin-001@tract.local`.
3. Open Suppliers: 49 suppliers. Check "Show all suppliers": 50, with SUP-038 marked "Not in your toys".
4. Refresh the page: you stay logged in. Click Log out: you are back on the login page.
5. Log in as `fin-002@tract.local`: 40 toys, none of FIN-001's records.
6. Log in with a wrong password: an error shows and you stay on the login page.
7. Open http://localhost:5173/toys in a new tab: you are sent to the login page (`sessionStorage` is per tab).

## Merge criteria

- [ ] No new dependencies: `pyproject.toml`, `uv.lock`, `package.json` and `package-lock.json` unchanged.
- [ ] Root `README.md` explains logging in through the UI and the toy and supplier pages.
- [ ] No database file or `data/` content committed; `roadmap.md` unchanged.
- [ ] PR opened from `phase-6-toy-list` to `main`, reviewed and merged by the author. Nothing is pushed without approval.

## Out of scope for validation

Toy detail (Phase 7), flagging and affected toys (Phases 8 to 10), search and polish (Phase 12).
