# Validation: Phase 11 Exposure Summary

Phase 11 is done and mergeable when every item below holds. This is the roadmap's done-when: dashboard numbers match the trace view.

## Definition of done

- [ ] **Numbers match the trace:** in every tested state (nothing flagged, one flag, two flags with a dual-sourced part, statuses set, after unflag), `GET /exposure-summary` equals the counts computed independently from `GET /affected-toys`.
- [ ] **Isolation proven:** FIN-002's summary never counts FIN-001's flags, toys or statuses, and the other way round; no token gets 401; the route guardrail passes.
- [ ] **Real-data spot check:** with `data/` present, FIN-001 flagging SUP-004 gives 13 of 36 toys, 7 of 381 parts, 1 of 49 suppliers, and 13 toys Orders halted. Skipped when `data/` is absent.
- [ ] **Stays current:** flagging, unflagging and changing a status update the Summary page without a reload, proven by frontend tests that fail if the invalidation is removed.
- [ ] **Faster tests:** `finisher_headers` no longer logs in; the suite is faster than the 72s measured on `main`, with every test still passing.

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

1. Log in as FIN-001 and open **Summary**: nothing is flagged, so it shows 0 of 36 toys and points to Suppliers.
2. On Suppliers, flag SUP-004 (Aequs Works). Open Summary: 13 of 36 toys, 7 of 381 parts, 1 of 49 suppliers flagged; 13 Orders halted.
3. Click a tile: it opens Affected toys, which lists 13 toys.
4. Set one toy to "Recalled", go back to Summary: 12 Orders halted, 1 Recalled.
5. Log out, log in as FIN-002: Summary shows nothing affected.
6. Log back in as FIN-001, unflag Aequs Works: Summary is back to 0.

## Merge criteria

- [ ] No new dependencies: `pyproject.toml`, `uv.lock`, `package.json` and `package-lock.json` unchanged.
- [ ] README updated: the Summary page and what each number counts.
- [ ] No progress marked in `roadmap.md`; no database file or `data/` content committed.
- [ ] PR opened from `phase-11-exposure-summary` to `main`, reviewed and merged by the author. Nothing is pushed without approval.

## Out of scope for validation

Units and value at risk, per-supplier breakdown, filtered links (Phase 12), other test-speed work.
