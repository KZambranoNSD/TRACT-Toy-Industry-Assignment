# Validation: Phase 3 Import

Phase 3 is done and mergeable when every item below holds. This is the roadmap's done-when: re-running the seed gives identical row counts, and spot checks pass.

## Definition of done

- [ ] Seeding the real `data/` produces exactly: finisher 8, supplier 50, factory 232, part 400, part_source 422, toy 305, bom_line 10648 (as in `schema.md`).
- [ ] Running the seed twice in a row produces identical counts.
- [ ] Every quirk rule is covered by a fixture test: Q1 (two toy records, each with its own parts list), Q2 (one part, two sources), Q3 (NULL address and city), Q8 (integer cents), and each fail-the-import rule leaves the database unchanged.

## Automated checks

Run from a clean checkout after `uv sync` and `npm install`. Frontend commands need Node 22 (`frontend/.nvmrc`).

| Check | Command | Pass condition |
| --- | --- | --- |
| Backend tests | `cd backend && uv run pytest` | All pass, including the importer tests (the real-data test runs when `data/` is present) |
| Backend lint | `cd backend && uv run ruff check .` | No errors |
| Backend format | `cd backend && uv run ruff format --check .` | No files would change |
| Frontend tests | `cd frontend && npm test -- --run` | All pass (no regressions) |
| Frontend lint | `cd frontend && npm run lint` | No errors |

## Manual verification

1. **Run the seed twice:** from `backend/`, run `uv run python -m app.seed` twice. Both runs print the same row-count report, matching the counts above.
2. **Inspect the database:** open `backend/tract.db` with `sqlite3`. `TOY-0092` has two `toy` rows (FIN-001 and FIN-004), each with its own `bom_line` rows; `PRT-0235` has one `part` row and two `part_source` rows (FAC-0104 and FAC-0008).
3. **Break a CSV copy on purpose:** copy `data/` to a temporary folder, change one `parts.csv` row's `supplier_id` so it disagrees with its factory, and run the seed with `TRACT_DATA_DIR` pointing at the copy. It fails with a message naming the file, row and rule, and the existing `tract.db` still has the previous counts.

## Merge criteria

- [ ] No database file or `data/` content committed; only small hand-made fixtures under `backend/tests/fixtures/`.
- [ ] Root `README.md` includes the seed step.
- [ ] No new dependencies in `pyproject.toml` or `uv.lock`.
- [ ] `roadmap.md` unchanged.
- [ ] PR opened from `phase-3-import` to `main`, reviewed and merged by the author. Nothing is pushed without approval.

## Out of scope for validation

API endpoints, auth, isolation and UI. Those are checked from Phase 4 on.
