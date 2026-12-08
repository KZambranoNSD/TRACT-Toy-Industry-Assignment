# Plan: Remove "Show all suppliers"

Each group ends with its checks green and a commit.

## 1. Backend

1. `scoping.py`: drop `include_all` from `list_suppliers` and `in_my_chain` from `SupplierRow`.
2. `api/suppliers.py`: drop the `all` query parameter and the `in_my_chain` field.
3. Tests: remove the view-all tests and assertions; add one proving `?all=true` returns only the caller's chain, for both Finishers. `uv run pytest`, `ruff check`, `ruff format --check`.

## 2. Frontend

1. `client.ts`: `getSuppliers()` without an argument; `Supplier` without `in_my_chain`.
2. `SuppliersPage`: remove the checkbox, the column, the `?all=1` parameter and the "Not in your toys" text; the query key becomes `['suppliers']`.
3. Tests: remove the Show all tests and fixtures; Search and Flagged only tests keep passing without it. `npm test -- --run`, `lint`, `format:check`, `build`.

## 3. Docs

1. `specs/mission.md`: the supplier-directory line lists only the Finisher's own suppliers, and says why.
2. `docs/PROJECT.md`: walkthrough step 3, the API table, the decisions bullet, and the clone URL.
3. Run everything in `validation.md`; open a PR after approval; tag `v1.1.0` after the merge, pushed only with approval.
