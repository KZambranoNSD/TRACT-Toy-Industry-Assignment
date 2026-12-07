# Plan: Phase 6 Toy List

Work in order. Each group ends with its tests green and a commit. Backend groups: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`. Frontend groups: `npm test -- --run`, `npm run lint`, `npm run format:check`, `npm run build`. Read `requirements.md` before starting.

## 1. `GET /toys` and CORS

1. Create `app/api/toys.py` with `GET /toys` (`CurrentFinisherId`, `list_toys`) and a `ToyOut` Pydantic model; register it in `app/main.py`.
2. Add `POST` to the CORS `allow_methods`.
3. Tests: FIN-001 gets only its `TOY-0001` record and FIN-002 only its two; no token gets 401; a CORS preflight for `POST /auth/login` from the configured origin is allowed.

## 2. `GET /suppliers` with the view-all toggle

1. Create `app/api/suppliers.py` with `GET /suppliers?all=` (`CurrentFinisherId`, `list_suppliers`) and a `SupplierOut` model; register it.
2. Tests: FIN-001 gets SUP-001 and SUP-002; FIN-002 also gets SUP-004; with `all=true` both get all four with `in_my_chain` true only for their own chain; no token gets 401. The route guardrail test still passes.

## 3. Frontend auth

1. Extend `src/api/client.ts`: a request helper that adds the bearer token and calls a registered 401 handler; `login`, `getMe`, `getToys`, `getSuppliers(all)` with typed responses.
2. Create `src/auth/AuthContext.tsx` (token in `sessionStorage`, `login`, `logout`, 401 handler that clears the token and the query cache) and `src/auth/RequireAuth.tsx` (redirect to `/login`).
3. Create `src/pages/LoginPage.tsx` and `src/components/Layout.tsx` (nav, email from `/auth/me`, Log out, health footer); set up the routes in `App.tsx` (`/` redirects to `/toys`).
4. Tests: a successful login stores the token and lands on `/toys`; a failed login shows the error; `/toys` without a token redirects to `/login`; logout clears the token; a 401 response logs out and shows "Session expired".

## 4. Toy list page

1. Create `src/pages/ToysPage.tsx`: loading, error and empty states, and a table with code, name, price formatted from cents, and units per year.
2. Add the plain stylesheet.
3. Tests: the table renders the API's toys with `$12.27`-style prices; the empty state shows when the list is empty.

## 5. Suppliers page with the toggle

1. Create `src/pages/SuppliersPage.tsx`: table of suppliers and a "Show all suppliers" checkbox that refetches with `all=true`; suppliers outside the chain are marked "Not in your toys".
2. Tests: unchecked shows only chain suppliers; checking it calls the API with `all=true` and shows the extra supplier with its mark.

## 6. Final verification and merge prep

1. Update the root `README.md`: logging in through the UI and what the toy and supplier pages show.
2. Run everything in `validation.md`; start both servers and hand the manual steps to the user.
3. Confirm no new dependencies, no `.db` or `data/` content committed, and `roadmap.md` unchanged.
4. Open a PR from `phase-6-toy-list` to `main` after approval; do not push without it.
