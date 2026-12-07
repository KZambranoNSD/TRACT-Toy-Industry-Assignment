# Requirements: Phase 2 Data Discovery

Roadmap phase 2. Branch: `phase-2-data-discovery`.

## Summary

Inspect the six source CSVs in `data/`, document their quirks, and define the normalized relational schema the importer (Phase 3) will load into SQLite. This phase produces documents only. Its roadmap done-when: data quirks and schema are written down in `specs/`.

## Scope

### In scope

- Inspect all six CSVs: `finishers.csv`, `suppliers.csv`, `factories.csv`, `toys.csv`, `parts.csv`, `bill_of_materials.csv`.
- `data-quirks.md`: findings per CSV (row counts, key uniqueness, nulls, format issues, duplicates, orphaned references), each backed by a count and an example. Every quirk states a resolution rule for the importer (drop, dedupe, coerce, or reject).
- `schema.md`: the normalized schema as Markdown tables (columns, types, keys, FKs, constraints), a CSV-to-table column mapping, and a Mermaid `erDiagram`.
- `summary.md`: a study report for the author: what was inspected, what was found, each schema decision and why, and questions to be ready to defend.

### Out of scope

- Any application code: SQLAlchemy models, `db.py`, the seed script (Phase 3).
- Committed profiling scripts; inspection scripts are throwaway.
- New dependencies (no pandas).
- Auth, isolation, API, and UI work (Phases 4+).
- Committing any CSV data; `data/` stays gitignored.
- Marking progress in `roadmap.md`.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Branch | `phase-2-data-discovery`, created from `origin/main` | Phase 1 is merged; follows the `phase-N-name` convention |
| Inspection method | Python stdlib `csv` in throwaway scripts run with `uv run`, not committed | No new dependency; tech-stack.md lists none for data work. Findings live in the docs |
| Schema format | Markdown tables plus a Mermaid ER diagram | Renders on GitHub; readable without tooling |
| Recording findings | Append to `data-quirks.md` after each task group and commit | Nothing lives only in a scratch script |
| Quirk handling | Every quirk gets an explicit resolution rule | Phase 3 should need no new decisions (mission: messy data normalized on import) |
| Study report | Walkthrough with rationale, in `summary.md` | Supports the "defensible choices" principle |

## Context

- Phase 1 (scaffold) is merged to `main`; the backend and frontend skeletons exist. No database or models yet.
- `data/` is gitignored, so source files are available locally but not in the repo. Docs may quote small samples only.
- Row counts seen at first glance (lines including header): `bill_of_materials` 10464, `parts` 423, `factories` 232, `toys` 306, `suppliers` 51, `finishers` 9. Verified counts (excluding header) are in `data-quirks.md`; `factories.csv` has no trailing newline, so `wc -l` reports 232 although the file has 233 lines (header plus 232 data rows).
- Relationships implied by headers: toy belongs to finisher; bill of materials links toy to part with a quantity; part has a supplier and a factory; factory belongs to a supplier.
- Mission principles that apply: "Messy data is normalized on import", "Isolation is enforced by the API" (the schema must make `finisher_id` scoping possible for every toy-derived query), "Deliberate small scope", "Defensible choices".
- Tech stack: SQLite via SQLAlchemy 2.x, tables created on seed with no migrations, so the schema doc is the source of truth for Phase 3 models.
