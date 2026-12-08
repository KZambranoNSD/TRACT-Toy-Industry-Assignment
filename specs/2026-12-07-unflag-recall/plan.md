# Plan: Phase 10 Unflag and Recall Status

Work in order. Each group ends with its tests green and a commit. Backend groups: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`. Frontend groups: `npm test -- --run`, `npm run lint`, `npm run format:check`, `npm run build`. Read `requirements.md` before starting.

## 1. Unflag API

1. Add the `ToyStatus` model (`toy_status` table) to `app/models.py` with the status check constraint; add `toy_status` to the seed's row-count report.
2. Add `unflag_supplier` to `app/scoping.py`: delete the caller's flag, then the caller's status rows for toys no longer affected, in one commit.
3. Add `DELETE /suppliers/{supplier_id}/flag` (204, 404 "Flag not found"), and `DELETE` to the CORS methods in `app/main.py`.
4. Tests: `create_all` creates the table and an unknown status is rejected; fixture and real-data counts include `toy_status: 0`; unflag removes the flag; with SUP-001 and SUP-002 flagged and a status on TOY-0001, unflagging SUP-002 keeps the status and unflagging SUP-001 removes it; reflagging shows no old status; FIN-001 unflagging SUP-004 (FIN-002's flag), an unflagged supplier or an unknown ID gets 404 and FIN-002's flag is intact; 401; preflight for `DELETE`; the route guardrail passes; `finisher_id` is required.

## 2. Status API

1. Add `set_toy_status` to `app/scoping.py`, and the status row to `AffectedToy` in `list_affected_toys`, keeping it one statement.
2. Add `PUT /affected-toys/{toy_id}/status` (body `{status}`, response `{status, updated_at, updated_by}`), and `status`, `status_updated_at`, `status_updated_by` on each toy in `GET /affected-toys`.
3. Tests: an affected toy with no row reads `orders_halted` with nulls; setting each status persists and shows in `GET /affected-toys`; moving back is allowed; FIN-001 setting the status of FIN-002's TOY-0002, of its own toy with nothing flagged, or of an unknown ID gets 404 and writes nothing; FIN-002 never sees FIN-001's status on its own TOY-0001 record; 422 for an unknown status; 401; preflight for the status `PUT`; the single-statement test still passes.

## 3. Unflag on the Suppliers page

1. Add `unflagSupplier(id)` to `src/api/client.ts` (a 204 has no body).
2. On `SuppliersPage`, an "Unflag" button next to the badge opens the inline confirmation; Confirm sends `DELETE` and invalidates `['suppliers']`, `['toy']` and `['affected-toys']`; Cancel closes it; errors show inline.
3. Tests: Confirm sends `DELETE` and the row shows the Flag button again; Cancel sends nothing; an API error is shown; the Affected toys page updates after unflagging (with `staleTime: Infinity`).

## 4. Status on the Affected toys page

1. Add the status fields and `ToyStatus` type, and `setToyStatus(toyId, status)`, to `src/api/client.ts`.
2. On `AffectedToysPage`, a Status column with a labelled dropdown per toy and "Updated {date} by {email}" once set; changing it sends the `PUT`, disables the dropdown while saving and invalidates `['affected-toys']`; errors show inline.
3. Tests: the default shows "Orders halted" with no update line; changing it sends the `PUT` with the new status and shows the saved status and update line; an API error is shown.

## 5. Docs and final verification

1. README "Use the app": unflagging and its cleanup, the status dropdown and what each status means; the seed section notes that a reseed also removes statuses.
2. Run everything in `validation.md`.
3. Confirm no new dependencies and no `.db` or `data/` content committed; no progress marked in `roadmap.md`.
4. Open a PR from `phase-10-unflag-recall` to `main` after approval; do not push without it.
