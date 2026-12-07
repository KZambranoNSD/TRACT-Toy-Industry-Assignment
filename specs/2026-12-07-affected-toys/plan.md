# Plan: Phase 9 Affected Toys

Work in order. Each group ends with its tests green and a commit. Backend groups: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`. Frontend groups: `npm test -- --run`, `npm run lint`, `npm run format:check`, `npm run build`. Read `requirements.md` before starting.

## 1. Scoped trace query

1. Add `list_affected_toys(session, finisher_id)` to `app/scoping.py`: one statement over the caller's toys → `bom_line` → `part_source` → `factory` → `supplier`, outer-joined to the caller's flags and limited to parts with a flagged source; group by toy in Python into paths (flagged sources) with alternatives (unflagged sources of the same part). Toys by toy code, paths by part ID then factory ID.
2. Tests (`tests/test_scoping.py`): nothing flagged gives an empty list; FIN-001 flagging SUP-001 gives TOY-0001 with paths PRT-0001 ×4 via FAC-0001 and PRT-0002 ×2 via FAC-0002, the latter with alternative SUP-002; flagging SUP-002 too gives three paths and no alternatives; FIN-002 flagging SUP-004 gives only TOY-0002 via PRT-0004 ×3; FIN-001's flag never affects FIN-002's toys (including FIN-002's own TOY-0001 record); `finisher_id` is required.

## 2. Affected toys endpoint

1. Add `GET /affected-toys` in a new `app/api/affected_toys.py` with Pydantic output models (reusing `FlagOut`), and register the router in `app/main.py`.
2. Tests (new `tests/test_api_affected_toys.py`): the full response shape for FIN-001 flagging SUP-001; empty list with no flags; FIN-002 sees nothing from FIN-001's flags and FIN-001 nothing from FIN-002's; 401 without a token; the route guardrail passes; real-data spot check (skipped without `data/`): FIN-001 flagging SUP-004 gives 13 toys and 18 paths, with TOY-0092 via PRT-0033 ×8 (FAC-0018) and PRT-0249 ×6 (FAC-0019).

## 3. Affected toys page

1. Add the `AffectedToy` and `AffectedPath` types and `getAffectedToys()` to `src/api/client.ts`.
2. Add `src/pages/AffectedToysPage.tsx` at `/affected-toys` with a nav link in `Layout`: one entry per toy (name links to its detail page) with one line per path and the "Flagged" badge; the alternative note for dual-sourced parts; loading, error and empty states.
3. On `SuppliersPage`, link the "Flagged" badge to `/affected-toys`, and add `['affected-toys']` to the flag mutation's invalidations.
4. Tests (new `src/pages/AffectedToysPage.test.tsx`, and `SuppliersPage.test.tsx`): paths render with quantities, factory and supplier; the alternative note shows; the toy name links to its detail page; the empty state shows; an API error shows; the nav link opens the page; the badge links to the page; flagging on the Suppliers page refetches affected toys.

## 4. Docs and final verification

1. README: the Affected toys page, the badge link, and how dual-sourced parts are treated, in "Use the app"; tick the three minimum items in "The Task".
2. Run everything in `validation.md`.
3. Confirm no new dependencies and no `.db` or `data/` content committed; no progress marked in `roadmap.md`.
4. Open a PR from `phase-9-affected-toys` to `main` after approval; do not push without it.
