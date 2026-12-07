# Validation: Phase 5 Isolation

Phase 5 is done and mergeable when every item below holds. This is the roadmap's done-when: tests prove a user cannot read or modify another Finisher's data.

## Definition of done

- [ ] `get_current_finisher_id` resolves the Finisher from the database-loaded user, never from a request parameter, and every Phase 4 401 case still holds.
- [ ] `list_toys` returns only the caller's toy records; `get_toy` returns `None` for another Finisher's record, including the other record of a shared `toy_code`.
- [ ] `list_suppliers` by default returns only suppliers in the caller's chain (FIN-001 does not see SUP-004).
- [ ] `list_suppliers(include_all=True)` returns every supplier, with `in_my_chain` true only for the caller's own chain.
- [ ] `get_supplier`, the lookup for writes, returns `None` for a supplier outside the caller's chain, even though "view all" lists it.
- [ ] Every function in `app/scoping.py` requires a `finisher_id` argument with no default.
- [ ] The route-inventory test passes for the real app and catches a deliberately unscoped route.

## Automated checks

Run from a clean checkout after `uv sync` and `npm install`. Frontend commands need Node 22 (`frontend/.nvmrc`).

| Check | Command | Pass condition |
| --- | --- | --- |
| Backend tests | `cd backend && uv run pytest` | All pass, including every case above |
| Backend lint | `cd backend && uv run ruff check .` | No errors |
| Backend format | `cd backend && uv run ruff format --check .` | No files would change |
| Frontend tests | `cd frontend && npm test -- --run` | All pass (no regressions) |
| Frontend lint | `cd frontend && npm run lint` | No errors |

## Manual verification

1. Seed and start the API; log in as `fin-001@tract.local` and `fin-002@tract.local`. `GET /auth/me` returns FIN-001 and FIN-002 respectively.
2. Read `app/scoping.py` end to end: every query filters by the `finisher_id` argument (or, for "view all", reads only supplier reference data).

## Merge criteria

- [ ] No new dependencies in `pyproject.toml` or `uv.lock`.
- [ ] No database file or `data/` content committed.
- [ ] `roadmap.md` unchanged.
- [ ] PR opened from `phase-5-isolation` to `main`, reviewed and merged by the author. Nothing is pushed without approval.

## Out of scope for validation

HTTP endpoints for toys and suppliers and the UI toggle (Phase 6 onward); flags and recalls (Phases 8 and 10).
