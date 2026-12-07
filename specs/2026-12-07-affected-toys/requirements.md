# Requirements: Phase 9 Affected Toys

Roadmap phase 9. Branch: `phase-9-affected-toys`.

## Summary

A Finisher sees which of its toys are affected by the suppliers it has flagged, and why: each affected toy lists every path from the toy through a part and a factory to a flagged supplier. This is the assignment's third minimum item. Roadmap done-when: each affected toy shows the path back to the flagged supplier.

## Scope

### In scope

- **Scoped trace query** (`app/scoping.py`): `list_affected_toys(session, finisher_id)` returns the caller's toys that use at least one part made for a supplier the caller flagged, with every such path. One SQL statement: the caller's toys → `bom_line` → `part_source` → `factory` → `supplier`, outer-joined to the caller's `supplier_flag` rows and limited to parts with at least one flagged source. Rows are grouped by toy in Python: flagged rows become paths, unflagged rows of the same part become that path's alternatives.
- **`GET /affected-toys`** (`app/api/affected_toys.py`): a list of affected toys ordered by toy code, each with `id`, `toy_code`, `name` and `paths`. A path has the part (`part_id`, `name`, `quantity` per toy), the factory (`factory_id`, `name`, `city`, `country`), the flagged supplier (`supplier_id`, `name`, `hq_country`, `flag`) and `alternatives`: the part's other suppliers the caller has not flagged (`supplier_id`, `name`). Paths are ordered by part ID, then factory ID. Empty list when nothing is flagged or no toy is affected. 401 without a token.
- **Frontend:**
  - A new **Affected toys** page at `/affected-toys`, with a nav link next to Toys and Suppliers.
  - One entry per affected toy: its code and name (the name links to `/toys/{id}`), then one line per path: part ID, name and quantity → factory ID, name and place → supplier name with the "Flagged" badge. A path whose part also has an unflagged source says so, e.g. "Also made for Keyuan Works (not flagged)".
  - Empty state: no toys are affected, with a pointer to flag a supplier on the Suppliers page.
  - The "Flagged" badge on the Suppliers page links to the Affected toys page.
  - Flagging a supplier also invalidates the `['affected-toys']` query, so the page is current without a reload.
- **Docs:** README "Use the app" gains the Affected toys page and how dual-sourced parts are treated; the README's "The Task" checklist ticks the three minimum items.

### Out of scope

- Unflag, order-halt and recall status per affected toy (Phase 10).
- Exposure counts or a dashboard (Phase 11).
- Filtering the page by supplier, search, or a flagged filter (Phase 12). The badge link opens the whole page, not a filtered view.
- Affected suppliers further down the chain (Basic Materials): not modelled.
- Manual browser verification: automated tests only for this phase.
- New dependencies.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Feature name | `affected-toys`: branch `phase-9-affected-toys`, folder `specs/2026-12-07-affected-toys/` | Matches the roadmap wording and the `phase-N-name` convention |
| Where the trace lives | A new page and endpoint, grouped by toy | User choice. Matches the done-when ("each affected toy shows the path"), and Phase 10's per-toy recall status needs a per-toy home. A toy hit by two flagged suppliers appears once, with both paths |
| Dual-sourced parts | A toy is affected if any source of a part is flagged; the path notes the part's unflagged alternatives | User choice. The data does not say which source supplied which units (Q2), so the conservative reading counts any path; the note tells the Finisher an alternative exists |
| Path detail | Part (with quantity per toy) → factory (city, country) → flagged supplier | User choice. The same fields the toy detail page shows, so an audit can follow the chain |
| Query shape | One scoped SQL statement, grouped in Python | User choice. One query however many toys, versus one query set per toy with `get_toy_chain` |
| Scope of flags | Only the caller's own flags count; another Finisher's flag on a shared supplier never affects the caller's toys | Mission: each user sees and acts only on its own Finisher's data |
| Links | Nav link "Affected toys"; each toy name links to its detail page; the "Flagged" badge on the Suppliers page links to the Affected toys page | User choice |
| Cache | The flag mutation invalidates `['suppliers']`, `['toy']` and `['affected-toys']` | Every page reflects a new flag without a reload |
| Verification | Automated tests only, including a real-data spot check | User choice |

## Context

- Phase 8 added `supplier_flag` (one row per Finisher and supplier), `flags_by_supplier`, and the `flag` field on suppliers in `GET /suppliers` and `GET /toys/{id}`. `FlagOut` and `flag_out` live in `app/api/suppliers.py`.
- Phase 7's toy detail shows the same chain for one toy; this page shows only the flagged paths across all toys.
- Fixtures (`backend/tests/fixtures/README.md`): TOY-0001 (both Finishers) uses PRT-0001 ×4 from FAC-0001 (SUP-001) and PRT-0002 ×2, dual-sourced at FAC-0002 (SUP-001) and FAC-0003 (SUP-002). FIN-002's TOY-0002 uses PRT-0004 ×3 from FAC-0005 (SUP-004).
- Real data, FIN-001 flagging SUP-004 (Aequs Works): 13 affected toys through 18 paths; TOY-0092 via PRT-0033 ×8 (FAC-0018) and PRT-0249 ×6 (FAC-0019). One flagged supplier affects 4 to 34 of a Finisher's 35 to 42 toys; 22 parts are dual-sourced.
- Phase 10 adds unflag and recall status on top of this page.
