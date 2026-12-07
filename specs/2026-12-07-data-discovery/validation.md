# Validation: Phase 2 Data Discovery

Phase 2 is done and mergeable when every item below holds. This is the roadmap's done-when: data quirks and schema are written down in `specs/`.

## Definition of done

- [ ] `data-quirks.md` has a section for each of the six CSVs, with row counts, key uniqueness, nulls, format issues, and every finding backed by a count and an example.
- [ ] Every documented quirk has a resolution rule (drop, dedupe, coerce, or reject), so Phase 3 needs no new decisions.
- [ ] `schema.md` maps every CSV column to a table column or marks it explicitly dropped, and defines keys, foreign keys, and constraints for each table.
- [ ] `schema.md` includes a Mermaid ER diagram consistent with the tables.
- [ ] `summary.md` exists as a study walkthrough with rationale and a "questions to be ready to defend" section.

## Automated checks

Run from a clean checkout after `uv sync` and `npm install`.

| Check | Command | Pass condition |
| --- | --- | --- |
| Backend tests | `cd backend && uv run pytest` | All pass |
| Backend lint | `cd backend && uv run ruff check .` | No errors |
| Backend format | `cd backend && uv run ruff format --check .` | No files would change |
| Frontend tests | `cd frontend && npm test -- --run` | All pass |
| Frontend lint | `cd frontend && npm run lint` | No errors |
| Diff scope | `git diff main --stat` | Only files under `specs/` changed |

## Manual verification

1. Pick three quirks from `data-quirks.md` and confirm each against the CSVs in `data/` (count and example match).
2. Preview the Mermaid diagram in `schema.md` (GitHub or an editor): it renders, and its entities and relationships match the tables.

## Merge criteria

- [ ] `data/` is not committed; docs quote only small samples.
- [ ] `roadmap.md` is unchanged.
- [ ] No application code, dependencies, or scratch scripts added.
- [ ] PR opened from `phase-2-data-discovery` to `main`, reviewed and merged by the author. Nothing is pushed without approval.

## Out of scope for validation

Importer behavior, database contents, and API or UI changes. Those are checked from Phase 3 on.
