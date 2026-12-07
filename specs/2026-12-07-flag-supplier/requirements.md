# Requirements: Phase 8 Flag Supplier

Roadmap phase 8. Branch: `phase-8-flag-supplier`.

## Summary

A Finisher can flag a supplier in its own chain as using child labor, with an optional note. The flag is stored per Finisher, shown on the Suppliers page and on toy detail pages, and survives a refresh. This is the assignment's second minimum item and the app's first write. Roadmap done-when: flagging persists and is visible on refresh.

## Scope

### In scope

- **`supplier_flag` table** (`app/models.py`): `id`, `finisher_id` (FK, indexed), `supplier_id` (FK), `flagged_at` (UTC), `flagged_by` (the user's email), `note` (optional, up to 500 characters); `UNIQUE (finisher_id, supplier_id)`.
- **Seed:** the table is dropped and recreated with the rest. Before dropping, the seed counts existing flags and reports "removed N flags"; the row-count report includes `supplier_flag`.
- **Scoped queries** (`app/scoping.py`): `flag_supplier(session, finisher_id, supplier_id, flagged_by, note)` returns the flag, or `None` when `get_supplier` finds no supplier in the caller's chain; an existing flag is returned unchanged. `flags_by_supplier(session, finisher_id)` returns the caller's flags keyed by supplier ID. `list_suppliers` rows gain the caller's flag.
- **`PUT /suppliers/{supplier_id}/flag`** with body `{"note": "..."}` (note optional): 200 with the flag; 404 "Supplier not found" outside the caller's chain or unknown; 401 without a token; 422 for a note over 500 characters.
- **Flag state in existing reads:** `GET /suppliers` rows and each `supplier` in `GET /toys/{id}` sources gain `flag: {flagged_at, flagged_by, note} | null`, always the caller's own flag.
- **Frontend:**
  - Suppliers page: a "Flag" button on each row in the caller's chain opens an inline note field with Confirm and Cancel (no browser dialogs). Flagged rows show a "Flagged" badge with date, who, and the note. Rows outside the chain (view-all) get no Flag button.
  - Toy detail page: a flagged supplier is marked "Flagged" in its source lines and in the supplier summary.
  - After flagging, the suppliers and toy queries are invalidated so every page shows the new flag; an API error is shown inline.
- **Docs:** README (how to flag; a reseed removes all flags); `data-quirks.md` Q4 updated (SUP-038 cannot be flagged); the three settled Phase 8 items removed from `roadmap.md`'s open decisions.

### Out of scope

- Unflag, editing the note, order-halt and recall status (Phase 10).
- Affected-toys trace view (Phase 9). The toy detail badges only mark flagged suppliers.
- A flagged filter or search (Phase 12).
- Flag history or an audit log beyond `flagged_at` and `flagged_by`.
- Keeping flags across a reseed.
- New dependencies.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Branch | `phase-8-flag-supplier` from `origin/main` after the Phase 7 merge | `phase-N-name` convention |
| Reseed vs. flags (open decision) | A reseed resets flags. The seed reports how many it removed, and the README warns | User choice. Keeps one code path in the seed and fits "tables created on seed, no migrations"; the seed is a developer action, not something users run |
| Who can be flagged (open decision) | Only suppliers in the caller's chain, through `get_supplier`; anything else is 404. SUP-038 (no factories, Q4) cannot be flagged, and Q4 is updated | User choice. Keeps the Phase 5 rule; a flag on a supplier that touches none of your toys has no effect |
| Scope of a flag | Per Finisher: `UNIQUE (finisher_id, supplier_id)`; reads only ever return the caller's flag | Mission: each user sees and acts only on its own Finisher's data. Two Finishers can flag the same shared supplier independently |
| Flag data | `flagged_at`, `flagged_by` (email) and an optional note (max 500) | User choice: who, when, and why. Email rather than a user FK, since users are rebuilt on reseed |
| Endpoint | `PUT /suppliers/{id}/flag`, idempotent: a second flag returns the existing one unchanged (200) | User choice. Retrying or double-clicking is safe; editing a flag is Phase 10 territory |
| "Cannot modify" proof (open decision) | Cross-Finisher HTTP tests: FIN-001 flagging SUP-004 (FIN-002 only), SUP-003 or an unknown ID gets 404 and writes nothing; FIN-002 never sees FIN-001's flag | Phase 5's done-when, now proven over HTTP on the first write endpoint |
| Flag state in reads | A `flag` field on `GET /suppliers` rows and on suppliers in `GET /toys/{id}` | User choice: one request per page; no client-side merging |
| UI | Flag from the Suppliers page with an inline note form; "Flagged" badges on the Suppliers page and the toy detail page | User choice; avoids browser dialogs; flagged state visible wherever suppliers appear |
| Cache | The flag mutation invalidates `['suppliers']` and `['toy']` queries | Every page reflects the new flag without a reload |

## Context

- Phase 5 rule: writes go through `get_supplier`, which only finds suppliers in the caller's chain. Phase 6 added `GET /suppliers` (with view-all); Phase 7 added `GET /toys/{id}`.
- `roadmap.md` "Open decisions carried forward" lists three Phase 8 items; this spec settles them, and they are removed from that list when this phase ships.
- Fixtures: SUP-001 and SUP-002 are in both Finishers' chains, SUP-004 in FIN-002's only, SUP-003 in neither. Real data: every Finisher reaches 49 of 50 suppliers; SUP-038 is in no chain.
- Manual verification is done by the user in the browser (Claude starts the servers and hands over the steps).
