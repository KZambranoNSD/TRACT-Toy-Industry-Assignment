# Plan: Phase 3 Import

Work in order. Each group ends with its tests green (`uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`) and a commit. Read `schema.md` and `data-quirks.md` in `specs/2026-12-07-data-discovery/` before starting.

## 1. Database foundation

1. Add `data_dir` (default `../data`) and `database_url` (default `sqlite:///./tract.db`) to `Settings` in `app/config.py`.
2. Create `app/db.py`: `Base` (declarative), engine from `settings.database_url`, `SessionLocal`, and a helper that enables `PRAGMA foreign_keys=ON` on every SQLite connection.
3. Test: a session on a temporary SQLite file has foreign keys enforced.

## 2. Models

1. Create `app/models.py` with the seven tables exactly as in `schema.md`: columns, types, nullability, primary keys, foreign keys, indexes, `UNIQUE (toy_code, finisher_id)`, `UNIQUE (part_id, factory_id)`, and the `> 0` checks.
2. Add relationships needed to walk `toy -> bom_line -> part -> part_source -> factory -> supplier`.
3. Tests: `Base.metadata.create_all` on a temporary DB creates all seven tables; a duplicate `(toy_code, finisher_id)` and a non-positive price are rejected.

## 3. Fixtures and reference data

1. Create `backend/tests/fixtures/valid/` with six tiny CSVs (same headers as `data/`) that include: a Q1 duplicate toy under two Finishers, a Q2 part with two sources, a Q3 factory with empty address and city, a Q4 supplier with no factories, and a Q8 price with one decimal.
2. Create `app/seed.py` with a CSV reader (UTF-8, header check) and loaders for `finisher`, `supplier` and `factory` (empty address and city become NULL).
3. Tests: loading the fixtures gives the expected reference rows; the Q3 factory has NULL address and city; the Q4 supplier has no factories.

## 4. Parts and part sources

1. Loader for `part` (one row per distinct `part_id`) and `part_source` (one row per CSV row), with unit cost converted to integer cents via `Decimal`.
2. Enforce: the part's `supplier_id` equals its factory's supplier; a repeated `part_id` has the same name; money is positive with at most 2 decimals. Any violation raises an import error naming file, row and rule.
3. Tests: the Q2 part has one `part` row and two `part_source` rows; `4.4` is stored as `440`; each violation, in its own fixture variant, raises the error.

## 5. Toys and bill of materials

1. Loader for `toy`: one record per CSV row (Q1), source ID in `toy_code`, price in cents, positive integer volume.
2. Loader for `bom_line`: each `bill_of_materials` row is copied to every toy record with that `toy_code`; quantity must be a positive integer; unknown toy or part IDs raise the import error.
3. Tests: the Q1 toy has two records, each with its own full parts list; a dangling BOM reference and a zero quantity each raise the error.

## 6. Seed command and report

1. `seed()` drops and recreates all tables, then runs all loaders in one transaction; on any import error it rolls back, prints the error, and exits non-zero with nothing written.
2. `python -m app.seed` entry point printing a per-table row-count report.
3. Tests: seeding the valid fixtures twice gives identical counts; a failing fixture leaves an existing database unchanged; a real-data test (skipped when `data/` is absent) asserts 8 / 50 / 232 / 400 / 422 / 305 / 10648.
4. Add the seed step to the root `README.md` run instructions.

## 7. Final verification and merge prep

1. Run everything in `validation.md`, including the manual checks.
2. Confirm no `*.db`, `data/` content or new dependency is committed, and `roadmap.md` is unchanged.
3. Open a PR from `phase-3-import` to `main` after approval; do not push without it.
