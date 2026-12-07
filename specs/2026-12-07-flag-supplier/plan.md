# Plan: Phase 8 Flag Supplier

Work in order. Each group ends with its tests green and a commit. Backend groups: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`. Frontend groups: `npm test -- --run`, `npm run lint`, `npm run format:check`, `npm run build`. Read `requirements.md` before starting.

## 1. Flag model and seed reset

1. Add the `SupplierFlag` model (`supplier_flag` table) to `app/models.py` with the unique constraint and the 500-character note limit.
2. In `seed()`, count existing flags before dropping (0 if the table does not exist yet), report them as removed, and add `supplier_flag` to the row-count report.
3. Tests: `create_all` creates the table; a duplicate `(finisher_id, supplier_id)` is rejected; a seed after adding a flag reports 1 removed flag and leaves 0; the fixture and real-data counts include `supplier_flag: 0`.

## 2. Scoped flag queries

1. Add `flag_supplier` and `flags_by_supplier` to `app/scoping.py`; `list_suppliers` rows gain the caller's flag.
2. Tests: FIN-001 flags SUP-001 with a note; a second call returns the same flag unchanged; FIN-001 flagging SUP-004, SUP-003 or an unknown ID returns `None` and writes nothing; FIN-002 sees no flag on SUP-001 after FIN-001 flags it, and can flag it independently; both new functions require `finisher_id`.

## 3. Flag endpoint and flag state in reads

1. Add `PUT /suppliers/{supplier_id}/flag` (body `FlagIn {note?}`, response `FlagOut`) to `app/api/suppliers.py`.
2. Add `flag: FlagOut | null` to `SupplierOut` and to the supplier in `GET /toys/{id}` sources.
3. Tests: flag then `GET /suppliers` and `GET /toys/{id}` show it (who, when, note); flagging twice keeps the first flag; FIN-001 gets 404 for SUP-004, SUP-003 and an unknown ID and nothing is written; FIN-002 does not see FIN-001's flag in either read; 401 without a token; 422 for a 501-character note; the route guardrail passes.

## 4. Suppliers page flag action

1. Add `FlagInfo` types, the `flag` field and `flagSupplier(id, note)` to `src/api/client.ts`.
2. On `SuppliersPage`, add a Flag column: "Flag" button for in-chain rows, inline note field with Confirm and Cancel, "Flagged" badge with date, who and note; invalidate `['suppliers']` and `['toy']` on success; show API errors inline.
3. Tests: Confirm sends `PUT` with the note and the row shows the badge; Cancel sends nothing; a flagged row shows no Flag button; rows outside the chain have no Flag button; an API error is shown.

## 5. Flag badges on the toy detail page

1. Mark flagged suppliers "Flagged" in the source lines and the supplier summary of `ToyDetailPage`.
2. Tests: a flagged supplier is marked in both places; an unflagged one is not.

## 6. Docs and final verification

1. README: how to flag, and that a reseed removes all flags. `data-quirks.md` Q4: SUP-038 cannot be flagged (Phase 8 decision). `roadmap.md`: remove the three settled Phase 8 items from "Open decisions carried forward".
2. Run everything in `validation.md`; seed, start both servers and hand the manual steps to the user.
3. Confirm no new dependencies and no `.db` or `data/` content committed; no progress marked in `roadmap.md`.
4. Open a PR from `phase-8-flag-supplier` to `main` after approval; do not push without it.
