# Requirements: Remove "Show all suppliers"

Follow-up to the roadmap (after Phase 12 and `v1.0.3`). Branch: `remove-show-all`.

## Summary

The Suppliers page and `GET /suppliers?all=true` list every supplier in the system, marking those outside the caller's toys as "Not in your toys". In FairToy as the brief describes it, Finishers input their own suppliers: a supplier is in the system because some customer entered it. Listing suppliers outside the caller's chain reveals that another FairToy customer works with them, a commercial relationship the caller has no right to see. The option is removed from the page and the API, so a Finisher only ever sees the suppliers its own toys use.

## Scope

### In scope

- **API:** `GET /suppliers` takes no `all` parameter and returns only the caller's chain. `in_my_chain` is removed from the response (it would always be true). An `all=true` in the query is ignored like any unknown parameter.
- **Scoping:** `list_suppliers` loses `include_all`; `SupplierRow` loses `in_my_chain`.
- **Page:** the "Show all suppliers" checkbox, its "In your toys" column, the `?all=1` URL parameter and the "Not in your toys" text are removed. Search and Flagged only stay.
- **Client:** `getSuppliers()` takes no argument; the `Supplier` type loses `in_my_chain`.
- **Tests:** view-all tests are removed; a test proves `?all=true` still returns only the caller's chain, for both Finishers, so a supplier used only by FIN-002 is never listed for FIN-001.
- **Docs:** the mission's supplier-directory line; `docs/PROJECT.md` (walkthrough, API table, decisions, and the clone URL after the repo rename to `Toy-Industry-Assignment`).

### Out of scope

- CRUD for suppliers, parts and toys, and the per-Finisher ownership it needs (discussed; not started).
- A FairToy-curated supplier directory.
- Earlier phase specs: they record what was decided at the time and stay as written.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Where | Page and API | Removing only the checkbox would leave the listing available to any token holder |
| `in_my_chain` | Removed from the response | Always true once only the chain is listed; a field that never varies invites misreading |
| Unknown `all=true` | Ignored, not rejected | FastAPI's default for unknown query parameters; the result is the same safe list either way |
| Spec | This small spec, plus the mission update | Spec first (CLAUDE.md); the mission listed view-all as a feature |
| Release | PR, then tag `v1.1.0` | Changes the API (a parameter and a field removed), not only docs |
