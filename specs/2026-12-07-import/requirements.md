# Requirements: Phase 3 Import

Roadmap phase 3. Branch: `phase-3-import`.

## Summary

An idempotent seed command that loads the six CSVs in `data/` into SQLite using the schema in `specs/2026-12-07-data-discovery/schema.md` and the resolution rules in `data-quirks.md`. Roadmap done-when: re-running the seed gives identical row counts, and spot checks pass.

## Scope

### In scope

- `backend/app/db.py`: SQLAlchemy engine and session setup, database URL from settings.
- `backend/app/models.py`: the seven tables from `schema.md` (`finisher`, `supplier`, `factory`, `part`, `part_source`, `toy`, `bom_line`) with their keys, foreign keys, uniqueness and check constraints.
- `backend/app/seed.py`: the importer, run as `uv run python -m app.seed`, applying every rule Q1 to Q8 and printing a per-table row-count report.
- Settings in `app/config.py` for the data directory and database URL, overridable with `TRACT_` environment variables.
- Tests with small hand-made fixture CSVs in `backend/tests/fixtures/`, plus one test against the real `data/` that is skipped when `data/` is absent.
- A seed step in the root `README.md`.

### Out of scope

- Any API endpoint or UI that reads the data (Phases 6+).
- Users, login, isolation dependency (Phases 4 and 5).
- Flag and recall tables (Phases 8 and 10).
- Preserving user state across reseeds; none exists yet (see Decisions).
- Migrations, upserts, Docker, CI.
- New dependencies: only the stdlib (`csv`, `decimal`) and the existing SQLAlchemy and pydantic-settings.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Branch | `phase-3-import` from `origin/main` | `phase-N-name` convention |
| Idempotency | Drop and recreate all tables on every run | Matches tech-stack.md ("tables created on seed, no migrations"). Re-running cannot drift. Caveat: once Phase 8 adds user state (flags), a reseed would wipe it; that phase must revisit this |
| Bad data | Fail the whole import inside one transaction; nothing is written; the error names the file, row and broken rule | The current data has no such violations, so a failure means the data changed and the rules need revisiting. Skipping rows could silently leave gaps in the trace |
| Rules enforced as failures | Dangling reference; a part's `supplier_id` differing from its factory's supplier; a Q2 pair with different part names; non-positive or more-than-2-decimal money; non-positive integer quantity or volume; a `bill_of_materials` toy or part ID with no match | Each is a rule `schema.md` relies on |
| Entry point | `uv run python -m app.seed` from `backend/` | One command; no CLI flags to duplicate settings |
| Configuration | `app/config.py` gains `data_dir` (default `../data`) and `database_url` (default `sqlite:///./tract.db`), overridable as `TRACT_DATA_DIR` and `TRACT_DATABASE_URL` | Same settings the API will use; tests point them at fixtures and a temporary DB |
| Layout | Flat modules `app/db.py`, `app/models.py`, `app/seed.py` | The model is seven tables; packages would be premature |
| Models | SQLAlchemy 2.x declarative (`Mapped`, `mapped_column`); table and column names exactly as in `schema.md` | `schema.md` is the source of truth |
| Money | Parse with `Decimal`, store integer cents | Q8 |
| Tests | Fixture CSVs covering each quirk and each failure rule, plus a real-data count test skipped without `data/` | `data/` is gitignored, so a fresh clone must still pass |

## Context

- Phase 1 delivered the FastAPI skeleton (`app/main.py`, `app/config.py`, `app/api/health.py`) with pytest and ruff configured. SQLAlchemy 2.x is already a dependency.
- Phase 2 delivered `schema.md` (tables, mapping, expected counts 8 / 50 / 232 / 400 / 422 / 305 / 10648) and `data-quirks.md` (rules Q1 to Q8). A throwaway in-memory load already reproduced those counts.
- `.gitignore` already covers `data/`, `*.db`, `*.sqlite` and `*.sqlite3`.
- Mission principles that apply: "Messy data is normalized on import", "Defensible choices", "Deliberate small scope". The isolation path (`toy.finisher_id`) must exist in the models even though it is enforced only from Phase 5.
