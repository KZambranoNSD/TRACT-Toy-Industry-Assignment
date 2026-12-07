# Requirements: Phase 5 Isolation

Roadmap phase 5. Branch: `phase-5-isolation`.

## Summary

One FastAPI dependency resolves the caller's `finisher_id`, and one module holds every query that touches Finisher data, each requiring that `finisher_id`. Later endpoints use these and nothing else. Roadmap done-when: tests prove a user cannot read or modify another Finisher's data.

## Scope

### In scope

- `get_current_finisher_id` in `app/auth.py`, built on `get_current_user`, plus a `CurrentFinisherId` annotated type for routes.
- `app/scoping.py`, the only place that queries Finisher data:
  - `list_toys(session, finisher_id)`: the Finisher's toy records.
  - `get_toy(session, finisher_id, toy_id)`: one toy record, or `None` if it does not exist or belongs to another Finisher.
  - `list_suppliers(session, finisher_id, include_all=False)`: by default only suppliers reachable through the Finisher's own toys; with `include_all=True`, every supplier. Each row says whether the supplier is in the Finisher's chain (`in_my_chain`).
  - `get_supplier(session, finisher_id, supplier_id)`: a supplier in the Finisher's chain, or `None`. This is the lookup any later write (flagging, Phase 8) must use.
- Fixture extension: a supplier, factory and part used only by FIN-002's toys, so the tests can show a supplier visible to one Finisher and not the other.
- A route-inventory test: every registered route outside a public allowlist (`/health`, `/auth/login`, OpenAPI docs) must depend on `get_current_finisher_id`.
- A reusable test fixture giving bearer headers for two Finishers, for the isolation tests every later endpoint must add (CLAUDE.md).

### Out of scope

- New HTTP endpoints. `GET /toys` and the supplier list endpoint (with its "view all" toggle as a query parameter) come in Phase 6 and later; the UI toggle with them.
- Flag and recall tables (Phases 8 and 10). This phase only fixes the lookup rule they must use.
- Row-level security in the database, a multi-tenant ORM filter, or any query-interception magic.
- New dependencies.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Branch | `phase-5-isolation` from `origin/main` after the Phase 4 merge | `phase-N-name` convention |
| Dependency | `get_current_finisher_id` returns `user.finisher_id` from the database-loaded `User` | tech-stack.md: one dependency resolves the caller's Finisher. It is never taken from the token, a path or a query parameter |
| Query layer | Plain functions in `app/scoping.py`, `finisher_id` a required argument with no default | One choke point to audit (mission.md); explicit, no hidden filters |
| Supplier visibility | Default: only suppliers reachable via `toy -> bom_line -> part -> part_source -> factory -> supplier` for the caller's toys | A Finisher's supplier list is part of its own data |
| "View all" toggle | `list_suppliers(..., include_all=True)` returns every supplier, each marked `in_my_chain` | User request: browse the whole supplier directory. Supplier names and countries are shared reference data; nothing about other Finishers' toys, parts or flags is exposed, and `in_my_chain` only describes the caller |
| Writes | `get_supplier` and `get_toy` only find records in the caller's scope, even when "view all" is on | A Finisher can only act on what affects its own toys |
| Another Finisher's resource | Lookups return `None`; endpoints turn that into **404**, the same as a missing ID | Callers cannot probe which IDs other Finishers have |
| Guardrail | A route-inventory test fails if a non-public route lacks `get_current_finisher_id` | Catches a future endpoint that forgets scoping before review does |
| Fixtures | Add `SUP-004`, `FAC-0005`, `PRT-0004` (in `TOY-0002`, FIN-002 only); update the expected fixture counts | Today both fixture Finishers reach the same suppliers, so exclusion could not be shown |

## Context

- Phase 4 delivered `get_current_user` (bearer token, user loaded from the database, uniform 401) and the `client` test fixture seeded from `tests/fixtures/valid/`.
- Q1: the same `toy_code` can belong to two Finishers as two separate `toy` records (in the fixtures, `TOY-0001` for FIN-001 and FIN-002), so "same code, other Finisher's record" is a real isolation case.
- CLAUDE.md: "Every query that touches Finisher data is scoped by `finisher_id` through the single FastAPI dependency. Never rely on the UI to filter", and "Any new endpoint needs a test proving one Finisher cannot read or modify another's data".
- Mission principles that apply: "Isolation is enforced by the API, never by the UI", "Deliberate small scope", "Defensible choices".
