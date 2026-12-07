# Validation: Phase 9 Affected Toys

Phase 9 is done and mergeable when every item below holds. This is the roadmap's done-when: each affected toy shows the path back to the flagged supplier.

## Definition of done

- [ ] **Every path shown:** each affected toy lists every part → factory → flagged supplier path, with the part's quantity per toy; toys with no flagged path are absent; a dual-sourced part's path names its unflagged alternatives.
- [ ] **Isolation proven:** only the caller's own flags count, and only the caller's own toys are listed. FIN-002 never sees toys or paths from FIN-001's flags, and FIN-001 never from FIN-002's; no token gets 401; the route guardrail passes.
- [ ] **Real-data spot check:** with `data/` present, FIN-001 flagging SUP-004 (Aequs Works) gives 13 affected toys through 18 paths, including TOY-0092 via PRT-0033 ×8 (FAC-0018) and PRT-0249 ×6 (FAC-0019). Skipped when `data/` is absent.
- [ ] **Live after flagging:** flagging a supplier on the Suppliers page updates the Affected toys page without a reload (its query is invalidated), proven by a frontend test.
- [ ] **Links:** the nav link opens the page, each toy name opens its detail page, and the "Flagged" badge on the Suppliers page opens the Affected toys page.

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

None required for this phase: the user chose automated tests only.

## Merge criteria

- [ ] No new dependencies: `pyproject.toml`, `uv.lock`, `package.json` and `package-lock.json` unchanged.
- [ ] README updated: the Affected toys page and how dual-sourced parts are treated; the three minimum items in "The Task" ticked.
- [ ] No progress marked in `roadmap.md`; no database file or `data/` content committed.
- [ ] PR opened from `phase-9-affected-toys` to `main`, reviewed and merged by the author. Nothing is pushed without approval.

## Out of scope for validation

Unflag and recall status (Phase 10), exposure counts (Phase 11), filtering and search (Phase 12).
