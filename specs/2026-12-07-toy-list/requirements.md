# Requirements: Phase 6 Toy List

Roadmap phase 6. Branch: `phase-6-toy-list`.

## Summary

The first data endpoints and the first real UI. `GET /toys` and `GET /suppliers` return the caller's data through `app/scoping.py`, and the frontend gains a login screen, a toy list page and a suppliers page with the "view all" toggle chosen in Phase 5. Roadmap done-when: a logged-in user sees only their Finisher's toys.

## Scope

### In scope

- **`GET /toys`** (`app/api/toys.py`): the caller's toy records via `list_toys`, each with `id`, `toy_code`, `name`, `retail_price_cents`, `units_per_year`.
- **`GET /suppliers`** (`app/api/suppliers.py`): via `list_suppliers`; query parameter `all` (default `false`) is the view-all toggle. Each supplier has `supplier_id`, `name`, `hq_country`, `in_my_chain`.
- **CORS:** `allow_methods` gains `POST`, so the browser can call `/auth/login`.
- **Frontend API client** (`src/api/client.ts`): `login`, `getMe`, `getToys`, `getSuppliers(all)`. One request helper adds the bearer token and reports a 401 to a registered handler.
- **Auth in the frontend:** an auth context that keeps the token in `sessionStorage`, a route guard, logout, and 401 handling (see Decisions).
- **Pages and layout:**
  - `/login`: email and password form, error message on failure.
  - `/toys`: table of the Finisher's toys (code, name, price as `$12.27`, units per year). Rows do not link anywhere yet.
  - `/suppliers`: table of suppliers in the caller's chain, with a "Show all suppliers" checkbox. When checked, suppliers outside the chain are listed too and marked "Not in your toys".
  - `/` redirects to `/toys`.
  - A header with nav links (Toys, Suppliers), the user's email and a Log out button; the existing health status as a small footer.
- **Styling:** one small plain stylesheet.
- **README:** how to log in through the UI and what the two pages show.

### Out of scope

- Toy detail and the toy-to-supplier chain view (Phase 7).
- Flagging, affected toys, recall status (Phases 8 to 10); no flag column on the suppliers page yet.
- Search, sorting controls, pagination, polish (Phase 12). The largest Finisher has 42 toys, so no pagination is needed.
- Token refresh, "remember me", httpOnly cookies.
- New dependencies, backend or frontend.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Branch | `phase-6-toy-list` from `origin/main` after the Phase 5 merge | `phase-N-name` convention |
| Data access | Both endpoints take `CurrentFinisherId` and call only `app/scoping.py` | Phase 5: the single choke point; the route guardrail test covers them automatically |
| Toy fields | `id`, `toy_code`, `name`, `retail_price_cents`, `units_per_year` | Enough for the list; money stays integer cents in the API and is formatted in the UI |
| Supplier fields and toggle | `supplier_id`, `name`, `hq_country`, `in_my_chain`; `GET /suppliers?all=true` | Phase 5 decision: view-all exposes only supplier reference data, and `in_my_chain` describes only the caller |
| Supplier UI | Own `/suppliers` page with a "Show all suppliers" checkbox | User choice; keeps the toy list focused |
| Token storage | `sessionStorage` | User choice: survives a refresh, cleared when the tab closes. Like any script-readable token it is exposed if the page is compromised; acceptable for this assignment |
| 401 handling | `client.ts` calls a handler the auth context registers; it clears the token and the query cache and sends the user to `/login` with a "Session expired" note | User choice. A stale token never leaves the UI half logged in |
| Logout | Clears the token and the TanStack Query cache | Without clearing the cache, the next user in the same tab could briefly see the previous Finisher's cached toys |
| Styling | Minimal plain CSS, semantic tables and forms | User choice; no dependencies. Polish is Phase 12 |
| Frontend layout | `src/auth/` (context, guard), `src/pages/` (Login, Toys, Suppliers), `src/components/` (Layout, HealthStatus) | Small, conventional React structure |

## Context

- Phase 4: `POST /auth/login` (JSON) and `GET /auth/me`; tokens last 60 minutes. Phase 5: `CurrentFinisherId`, `list_toys`, `list_suppliers(include_all)`, the route guardrail test and the `finisher_headers` test fixture.
- On the real data each Finisher has 35 to 42 toys (305 in total). Every Finisher's chain reaches 49 of the 50 suppliers; only SUP-038 (no factories, Q4) is outside, so the toggle adds one row on real data. The fixtures show the difference more clearly (SUP-004 is FIN-002 only).
- The frontend already has React Router, TanStack Query, Vitest and Testing Library; API calls go through `src/api/client.ts` with the base URL from `VITE_API_URL` (CLAUDE.md).
- Open question carried from Phase 5, not decided here: whether SUP-038 can be flagged (data-quirks Q4) is a Phase 8 decision.
