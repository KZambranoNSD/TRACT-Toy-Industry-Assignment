# Requirements: Phase 10 Unflag and Recall Status

Roadmap phase 10. Branch: `phase-10-unflag-recall`.

## Summary

A Finisher can unflag a supplier, and can track each affected toy through order halt and recall. Every affected toy has one status: "Orders halted", "Recall in progress" or "Recalled". It is shown and changed on the Affected toys page. Unflagging removes the status of toys that are no longer affected. Roadmap done-when: status changes are persisted and reflected in the trace view.

## Scope

### In scope

- **`toy_status` table** (`app/models.py`): `toy_id` (FK to `toy.id`, primary key), `finisher_id` (FK, indexed), `status` (one of `orders_halted`, `recall_in_progress`, `recalled`, enforced by a check constraint), `updated_at` (UTC), `updated_by` (the user's email). A row exists only once a status was set; an affected toy with no row is "Orders halted".
- **Seed:** `toy_status` is dropped and recreated with the rest, and appears in the row-count report. Statuses exist only with flags, so a reseed already resets them with the flags.
- **Scoped queries** (`app/scoping.py`):
  - `unflag_supplier(session, finisher_id, supplier_id)`: deletes the caller's flag and then the caller's `toy_status` rows for toys no longer affected by any of its flags, in one transaction; returns `False` when the caller has no flag on that supplier.
  - `set_toy_status(session, finisher_id, toy_id, status, updated_by)`: creates or updates the row; returns `None` when the toy is not the caller's or is not affected.
  - `list_affected_toys`: each `AffectedToy` gains its status row (or none), loaded in the same single statement.
- **`DELETE /suppliers/{supplier_id}/flag`:** 204 on success; 404 "Flag not found" when the caller has no flag on that supplier (unknown, outside the chain, or another Finisher's flag alike); 401 without a token.
- **`PUT /affected-toys/{toy_id}/status`** with body `{"status": "..."}`: 200 with `{status, updated_at, updated_by}`; any of the three statuses at any time (moving back is allowed, to fix a mistake); 404 "Toy not found" when the toy is not the caller's or is not affected; 422 for an unknown status; 401 without a token.
- **`GET /affected-toys`:** each toy gains `status` (default `orders_halted`), `status_updated_at` and `status_updated_by` (both `null` until a status is set).
- **CORS:** `DELETE` added to the allowed methods. Preflight tests for `DELETE /suppliers/{id}/flag` and `PUT /affected-toys/{id}/status`.
- **Frontend:**
  - Suppliers page: an "Unflag" button next to the "Flagged" badge opens an inline confirmation ("Unflag X? Toys no longer affected lose their recall status.") with Confirm and Cancel; no browser dialogs. On success the `['suppliers']`, `['toy']` and `['affected-toys']` queries are invalidated; an API error is shown inline.
  - Affected toys page: a Status column with a dropdown per toy (Orders halted, Recall in progress, Recalled) and, once set, "Updated {date} by {email}". Changing it sends the `PUT`, disables the dropdown while saving and invalidates `['affected-toys']`; an API error is shown inline.
- **Docs:** README "Use the app": unflagging and its cleanup, the status dropdown and what each status means; reseeding also removes statuses.

### Out of scope

- Editing a flag's note (left out in Phase 8, and still out): unflag and flag again instead.
- Unflagging from the Affected toys page.
- A status history or audit log beyond `updated_at` and `updated_by`.
- Enforcing the status order (forward only).
- Order or recall actions outside the app (notifying suppliers or retailers).
- Exposure counts (Phase 11); filtering by status or search (Phase 12).
- Manual browser verification: automated tests only for this phase.
- New dependencies.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Feature name | `unflag-recall`: branch `phase-10-unflag-recall`, folder `specs/2026-12-07-unflag-recall/` | Covers both halves of the roadmap item |
| Status model | One status per affected toy: Orders halted → Recall in progress → Recalled | User choice. One field, one dropdown; the mission says a Finisher halts orders once a supplier is flagged, so that is the starting state |
| Moving back | Any status at any time | User choice. A mis-click can be undone without unflagging |
| Granularity | One status per toy, whichever supplier caused it | User choice. Matches "recall state per affected toy"; a toy is recalled once |
| Storage | A `toy_status` row only once changed; no row means "Orders halted" | User choice. Flagging needs no extra writes |
| On unflag | The flag is deleted, then the status of every toy no longer affected by any of the caller's flags; a toy still affected by another flag keeps its status; flagging again starts at "Orders halted" | User choice. The trace view never shows a status for an unaffected toy, and no stale status comes back on reflag |
| Unflag endpoint | `DELETE /suppliers/{id}/flag`, 404 when the caller has no such flag | One resource per Finisher and supplier, as `PUT` created it; another Finisher's flag is indistinguishable from none |
| Status endpoint | `PUT /affected-toys/{toy_id}/status`, 404 unless the toy is the caller's and affected | Status belongs to the trace view; no status for unaffected toys |
| Unflag UI | Suppliers page only, inline confirmation | User choice. Same pattern as the flag form |
| CORS | Allow `DELETE`; preflight tests for both new writes | The Phase 8 bug (PUT blocked by CORS) was missed by faked-fetch tests; these tests keep it from recurring |
| Verification | Automated tests only | User choice |

## Context

- Phase 8 added `supplier_flag`, `flag_supplier` and `PUT /suppliers/{id}/flag`; Phase 9 added `list_affected_toys` (one statement, pinned by a query-count test) and `GET /affected-toys`. The `fix-cors-put` PR added `PUT` to CORS after it was found missing.
- Fixtures (`backend/tests/fixtures/README.md`): FIN-001's TOY-0001 uses SUP-001 (PRT-0001, PRT-0002) and SUP-002 (PRT-0002, dual-sourced), so flagging both and unflagging one keeps TOY-0001 affected. FIN-002's TOY-0002 uses SUP-004, which FIN-001 cannot reach.
- `toy.id` is one Finisher's toy record (Q1), so a status row belongs to one Finisher; `finisher_id` is stored too, so every query scopes on it directly.
