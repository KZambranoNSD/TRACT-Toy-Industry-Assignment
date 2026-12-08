# Requirements: Phase 11 Exposure Summary

Roadmap phase 11. Branch: `phase-11-exposure-summary`.

## Summary

A Finisher sees its child labor exposure at a glance on a new Summary page: how many of its toys are affected, through how many parts, by how many flagged suppliers, and how far the affected toys are through order halt and recall. Every number is counted from the same trace the Affected toys page shows. Roadmap done-when: dashboard numbers match the trace view.

This phase also makes the backend test suite faster, which doubled to about 70 seconds in Phase 10.

## Scope

### In scope

- **Counting** (`app/scoping.py`): `summarize_exposure(session, finisher_id)` returns an `ExposureSummary`:
  - `affected_toys`: toys in `list_affected_toys`; `total_toys`: the Finisher's toys.
  - `affected_parts`: distinct part IDs across the paths of those toys (a part used by two affected toys counts once); `total_parts`: distinct parts in the Finisher's toys.
  - `flagged_suppliers`: distinct suppliers across those paths, which are the Finisher's flagged suppliers (a flag is only possible inside the chain); `total_suppliers`: suppliers in the Finisher's chain.
  - `by_status`: affected toys per recall status (`orders_halted`, `recall_in_progress`, `recalled`), every status present, zero when none.
  - The affected numbers are counted in Python from the `list_affected_toys` result: one definition of "affected", shared with the trace view. The totals are plain scoped counts.
- **`GET /exposure-summary`** (`app/api/exposure.py`): the summary above; all zeros (with real totals) when nothing is flagged; 401 without a token.
- **Frontend:**
  - A new **Summary** page at `/summary` with a nav link: three tiles ("13 of 36 toys affected", "7 of 381 parts", "1 of 49 suppliers flagged") and the affected toys per status. Each tile links to the Affected toys page. Loading, error and nothing-flagged states (the nothing-flagged state points to the Suppliers page).
  - Flagging, unflagging and changing a status also invalidate `['exposure-summary']`, so the page is current without a reload.
- **Faster backend tests:** the `finisher_headers` test fixture signs each Finisher's token directly with `create_access_token` instead of logging in, so most tests skip two scrypt checks. Requests still go through the same token and user dependency, so isolation tests stay real. The login tests in `tests/test_api_auth.py` keep using `/auth/login`.
- **Docs:** README "Use the app": the Summary page and what each number counts.

### Out of scope

- Units per year or retail value at risk.
- A per-supplier breakdown.
- Filtered links (e.g. a status tile opening only "Recalled" toys): the filter is Phase 12.
- Making the Summary the landing page after login.
- Trends or history over time.
- Other test-speed changes (seed tests, real-data tests).
- New dependencies.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Feature name | `exposure-summary`: branch `phase-11-exposure-summary`, folder `specs/2026-12-08-exposure-summary/` | Matches the roadmap and mission wording |
| Numbers | Affected toys, parts and flagged suppliers, each with its total; affected toys per recall status | User choice. The roadmap's three counts; the status counts show recall progress (Phase 10) |
| Placement | New Summary page at `/summary`, nav link | User choice. `tech-stack.md` routing already lists a summary page |
| Source of the numbers | Counted from `list_affected_toys` in Python | User choice. One definition of "affected": the numbers match the trace view by construction, and a test compares them |
| Where counting lives | `summarize_exposure` in `app/scoping.py`, `finisher_id` required | User choice. Unit-tested next to the trace, under the scoping rules |
| Links | Every tile links to `/affected-toys` | User choice. Filtered views wait for Phase 12 |
| Freshness | Flag, unflag and status changes invalidate `['exposure-summary']` | User choice. Same pattern as Phases 9 and 10 |
| Test speed | `finisher_headers` signs tokens directly | User choice. Measured on `main`: about 77 tests use the fixture, and each setup logs in two users through scrypt (about 1.7s); the suite took 72s |
| Verification | Automated tests plus a manual browser check by the user | User choice |

## Context

- Phase 9's `list_affected_toys` is one statement; Phase 10 added each toy's status to it.
- Fixtures (`backend/tests/fixtures/README.md`): FIN-001 has one toy (TOY-0001) with parts PRT-0001 and PRT-0002 (dual-sourced, SUP-001 and SUP-002); FIN-002 has TOY-0001 and TOY-0002 (adds PRT-0004 from SUP-004, plus its other parts).
- Real data, FIN-001 flagging SUP-004 (Aequs Works): 13 of 36 toys, 7 of 381 parts, 1 of 49 suppliers; all 13 toys "Orders halted" until a status is set.
- `create_access_token(user_id)` lives in `app/auth.py`; `get_current_user` loads the user from the database, so a directly signed token is checked exactly like one from `/auth/login`.
