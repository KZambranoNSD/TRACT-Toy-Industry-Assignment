# Plan: Phase 11 Exposure Summary

Work in order. Each group ends with its tests green and a commit. Backend groups: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`. Frontend groups: `npm test -- --run`, `npm run lint`, `npm run format:check`, `npm run build`. Read `requirements.md` before starting.

## 1. Faster test logins

1. In `tests/conftest.py`, make `finisher_headers` sign each Finisher's token with `create_access_token` for its seeded user, instead of calling `/auth/login`.
2. Keep `tests/test_api_auth.py` on the real `/auth/login`.
3. Record the suite time before and after in the commit message; all tests still pass, including every isolation test.

## 2. Summary API

1. Add `ExposureSummary` and `summarize_exposure(session, finisher_id)` to `app/scoping.py`, counting from `list_affected_toys` plus scoped totals.
2. Add `GET /exposure-summary` in a new `app/api/exposure.py`, and register the router in `app/main.py`.
3. Tests (`tests/test_scoping.py` and a new `tests/test_api_exposure.py`): nothing flagged gives zeros with real totals; FIN-001 flagging SUP-001 gives 1 toy, 2 parts, 1 supplier; flagging SUP-002 too counts PRT-0002 once and 2 suppliers; status counts follow status changes and unflag; the summary equals counts computed independently from `GET /affected-toys` in each of these states; FIN-002's summary never counts FIN-001's flags, toys or statuses; 401; route guardrail; `finisher_id` required; real-data spot check (skipped without `data/`): FIN-001 flagging SUP-004 gives 13 of 36 toys, 7 of 381 parts, 1 of 49 suppliers, 13 Orders halted.

## 3. Summary page

1. Add the `ExposureSummary` type and `getExposureSummary()` to `src/api/client.ts`.
2. Add `src/pages/SummaryPage.tsx` at `/summary` with a nav link in `Layout`: tiles linking to `/affected-toys`, per-status counts, loading, error and nothing-flagged states.
3. Add `['exposure-summary']` to the flag, unflag and status invalidations.
4. Tests (new `src/pages/SummaryPage.test.tsx`, plus the Suppliers and Affected toys tests): the tiles and status counts render; the tiles link to Affected toys; the nothing-flagged state; an error; the nav link; the Summary updates after flagging, unflagging and a status change (with `staleTime: Infinity`, failing if the invalidation is removed).

## 4. Docs and final verification

1. README "Use the app": the Summary page and what each number counts.
2. Run everything in `validation.md`.
3. Confirm no new dependencies and no `.db` or `data/` content committed; no progress marked in `roadmap.md`.
4. Seed, start both servers and hand the manual steps to the user.
5. Open a PR from `phase-11-exposure-summary` to `main` after approval; do not push without it.
