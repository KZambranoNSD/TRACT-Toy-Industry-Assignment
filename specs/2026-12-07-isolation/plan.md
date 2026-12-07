# Plan: Phase 5 Isolation

Work in order. Each group ends with its tests green (`uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`) and a commit. Read `requirements.md` before starting.

## 1. Finisher dependency

1. Add `get_current_finisher_id` and the `CurrentFinisherId` annotated type to `app/auth.py`.
2. Make `GET /auth/me` use it for `finisher_id`, so the dependency is exercised by a real route.
3. Tests: each fixture user resolves to their own Finisher; every Phase 4 401 case still returns 401 through the new dependency.

## 2. Fixtures for isolation

1. Add `SUP-004`, `FAC-0005` and `PRT-0004` to the valid fixtures, with `PRT-0004` in `TOY-0002` (FIN-002 only); note it in `tests/fixtures/README.md`.
2. Update the expected fixture counts in the seed tests.
3. Add a `finisher_headers` test fixture returning bearer headers for FIN-001 and FIN-002.

## 3. Scoped toy queries

1. Create `app/scoping.py` with `list_toys` and `get_toy`.
2. Tests: each Finisher lists only its own toy records; FIN-001 gets `None` for FIN-002's `TOY-0001` and `TOY-0002` records by ID; an unknown ID also gives `None`.

## 4. Scoped supplier queries and the "view all" option

1. Add `list_suppliers(session, finisher_id, include_all=False)` returning suppliers with `in_my_chain`, and `get_supplier`.
2. Tests: FIN-001 sees SUP-001 and SUP-002 but not SUP-004; FIN-002 also sees SUP-004; with `include_all=True` both see all four suppliers, with `in_my_chain` true only for their own chain; `get_supplier` returns `None` for a supplier outside the caller's chain even though "view all" lists it.

## 5. Route-inventory guardrail

1. Test that walks `app.routes` and fails for any route outside the public allowlist that does not depend on `get_current_finisher_id`.
2. Test that the guardrail itself works: a throwaway unscoped route on a test app is reported.

## 6. Final verification and merge prep

1. Run everything in `validation.md`.
2. Confirm no new dependency, no `.db` or `data/` content committed, and `roadmap.md` unchanged.
3. Open a PR from `phase-5-isolation` to `main` after approval; do not push without it.
