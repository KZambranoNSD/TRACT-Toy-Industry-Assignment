# Plan: Phase 2 Data Discovery

Work in order. After each inspection group, write its findings into `data-quirks.md` and commit. Inspection scripts are throwaway (stdlib `csv`, run with `uv run`) and are not committed. Do not commit anything from `data/`.

## 1. Profile structure and keys

1. Confirm each CSV's header, delimiter, encoding, and row count (excluding header).
2. For each file, check primary-key uniqueness and empty or whitespace-only values per column.
3. Record per-column type observations (numeric, text, IDs) and value ranges for numeric columns.
4. Create `data-quirks.md` with a section per CSV and the structural findings; commit.

## 2. Check relationships and orphans

1. Check every reference resolves: `toys.finisher_id`, `factories.supplier_id`, `parts.supplier_id`, `parts.factory_id`, `bill_of_materials.toy_id`, `bill_of_materials.part_id`.
2. Check that each part's `factory_id` belongs to the same `supplier_id` as the part.
3. Find orphans in the other direction: suppliers without factories, parts used in no toy, toys with no parts.
4. Append findings with counts and examples to `data-quirks.md`; commit.

## 3. Find duplicates and format issues

1. Find exact and near-duplicate rows (same key repeated, same entity under different IDs, differing case or whitespace in names).
2. Check `bill_of_materials` for repeated `(toy_id, part_id)` pairs and non-positive or non-integer quantities.
3. Check formats: ID patterns, country names and spellings, price and cost values, odd characters (e.g. the em dash in factory names).
4. Append findings with counts and examples to `data-quirks.md`; commit.

## 4. Decide resolution rules

1. For every quirk in `data-quirks.md`, add a resolution rule: drop, dedupe (and which row wins), coerce, or reject the import.
2. Flag any quirk that needs a judgment call and note the reasoning.
3. Add a short summary table at the top of `data-quirks.md` listing quirks, counts, and rules; commit.

## 5. Define the normalized schema

1. Write `schema.md`: one table per entity with columns, types, primary keys, foreign keys, and constraints (including uniqueness on `(toy_id, part_id)` where applicable).
2. Confirm every toy-derived query can be scoped by `finisher_id`, and note how (join path from part and supplier back to a finisher).
3. Add the CSV-to-table column mapping, marking any column explicitly dropped and why.
4. Add the Mermaid `erDiagram` and check it matches the tables; commit.

## 6. Study report

1. Write `summary.md` as a walkthrough with rationale: what was inspected, key findings and numbers, each schema decision and why, what Phase 3 will do with this.
2. Add a "questions to be ready to defend" section with short answers.
3. Re-read all four docs for consistency (counts, names, rules match); commit.

## 7. Final verification and merge prep

1. Run everything in `validation.md`.
2. Confirm `git diff main --stat` shows changes only under `specs/` and nothing from `data/`.
3. Leave `roadmap.md` unmarked.
4. Open a PR from `phase-2-data-discovery` to `main` after approval; do not push without it.
