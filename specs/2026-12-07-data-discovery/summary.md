# Phase 2 Study Report: Data Discovery

A walkthrough of what Phase 2 did and why, for review before building on it. Details live in `data-quirks.md` (findings and rules) and `schema.md` (the model). This file explains the reasoning and prepares the questions a reviewer is likely to ask.

## 1. What we set out to do

The app has to answer one question for a Finisher: *if this supplier uses child labor, which of my toys are affected, and through which parts?* Every answer depends on the data being joined correctly, so before writing the importer we inspected the six CSVs, wrote down every oddity, decided how each is handled, and designed the schema around those decisions.

Method: throwaway Python scripts using only the standard library `csv` module (no pandas, so no new dependency), run with `uv run`. They were not committed; the findings are recorded in the docs with counts and examples instead. Work went in four passes: structure and keys, relationships, duplicates and formats, then rules and schema.

## 2. The data in one picture

```
finisher (8) -> toy (305 rows) -> bill_of_materials (10463) -> part (422 rows) -> factory (232) -> supplier (50)
```

- A **toy** belongs to a Finisher. Its **bill of materials** lists parts with quantities (1 to 12, 18 to 50 parts per toy).
- A **part** is made at a **factory**, and each factory belongs to a **supplier**.
- `parts.csv` also carries a `supplier_id`, which always equals the factory's supplier.

## 3. What we found

**The good news.** The files are technically clean: valid UTF-8, consistent ID formats, no stray whitespace, no spelling variants in countries or cities, no broken references in any of the six foreign keys, no repeated bill-of-materials pairs. Every toy has parts and every part is used.

**The two real problems** are repeated primary keys where the rows disagree:

- **Q1, toys:** 305 rows but 300 IDs. 5 toys appear under two Finishers each (e.g. TOY-0092, Comet Fort, under FIN-001 and FIN-004), with different prices and volumes.
- **Q2, parts:** 422 rows but 400 IDs. 22 parts appear with two different suppliers and factories each (e.g. PRT-0235, LED array, from SUP-022 and SUP-002). 269 of the 300 toys use at least one of these parts, so this choice shapes almost every trace.

**Minor findings:** 6 factories with no address or city (Q3), one supplier with nothing attached (Q4, SUP-038), 46 factories without parts (Q5), factory names reused by different plants (Q6), parts sharing name, supplier and factory under different IDs (Q7), and prices written without trailing zeros (Q8).

## 4. Decisions and why

### Q1: keep both toy rows, one per Finisher

Each row becomes its own toy record with a surrogate key; the source ID becomes `toy_code`, unique with `finisher_id`. Both copies get the same parts list.

- *Why:* the rows agree on what the toy is and differ only in Finisher-specific facts, which fits one design made for two Finishers.
- *Rejected:* keeping the first row (arbitrarily removes a toy from a Finisher) and excluding both (loses 5 toys and 185 parts-list rows).
- *Effect on isolation:* none negative. Each Finisher sees only its own record, and the parts list is copied per record so no row is shared.

### Q2: treat the part as dual-sourced

One `part` row per part ID; one `part_source` row per supplier/factory/cost. A toy is affected if any source of any of its parts belongs to a flagged supplier.

- *Why:* the rows agree on what the part is and differ only in who makes it. For child labor, over-reporting exposure is the safer mistake; dropping a source could hide a real link.
- *Rejected:* keeping the first row (could hide exposure in up to 269 toys) and excluding both (breaks those toys' parts lists).

### Q8: money as integer cents

Parse with `Decimal`, store cents (`39.5` becomes `3950`). SQLite has no exact decimal type and floats round, which is hard to defend for money. Verified: every price converts back exactly.

### Q3 to Q7: keep everything

Nothing is dropped. Empty addresses become NULL; SUP-038 and parts-less factories stay; same-name factories and parts stay distinct because their IDs, addresses and costs differ. Factory names are not identifiers, so the UI shows the ID or address too.

### Schema choices

| Choice | Reason |
| --- | --- |
| Source IDs as primary keys (except toy) | Unique, stable and readable; no extra mapping |
| Surrogate key on `toy` | `toy_id` alone is not unique (Q1) |
| `part` and `part_source` split | One part, several makers (Q2) |
| `parts.supplier_id` not stored | Always equals the factory's supplier; storing it twice invites drift. The importer checks it |
| Bill of materials copied per toy record | Every row belongs to exactly one Finisher |

Expected counts after import: finisher 8, supplier 50, factory 232, part 400, part_source 422, toy 305, bom_line 10648. A throwaway in-memory SQLite load with these constraints reproduced all of them.

## 5. How isolation works in this model

`toy.finisher_id` is the only link from a Finisher to data. Suppliers, factories and parts are shared reference data that a Finisher reaches only through its own toys:

```
finisher -> toy -> bom_line -> part -> part_source -> factory -> supplier
```

So every query starts with `WHERE toy.finisher_id = :caller`, applied by one FastAPI dependency (Phase 5). The affected-toys trace is that same path read backwards from a flagged supplier, stopping at the caller's toys.

## 6. What Phase 3 does with this

The importer creates these tables and loads the CSVs applying the rules: expand Q1 parts lists per toy record, split parts into `part` and `part_source`, convert money to cents, store empty addresses as NULL, and fail if a part's supplier ever disagrees with its factory's. The expected row counts are its spot checks, and re-running the seed must reproduce them.

## 7. Questions to be ready to defend

**Why not just delete the duplicate rows?**
Neither copy is obviously wrong, and the duplicates touch the core question. Deleting a part source could hide exposure to a flagged supplier in up to 269 toys; deleting a toy row would take a toy away from a Finisher at random.

**Doesn't keeping the Q1 toys twice break isolation?**
No. They become two separate records, each owned by one Finisher, each with its own copy of the parts list. A Finisher's queries filter on its own `finisher_id`, so it never sees the other record.

**Isn't over-reporting affected toys a problem?**
It's the deliberate trade-off. In this domain a missed link means selling a toy made with child labor; an extra link means a Finisher checks a toy that turns out fine. The trace shows which source caused the match, so a Finisher can see why.

**Why drop `parts.supplier_id`?**
It is redundant: in all 422 rows it equals the supplier of the part's factory. Keeping one source of truth removes the chance of the two disagreeing, and the importer fails loudly if a future file breaks that rule.

**Why integer cents instead of a decimal column?**
SQLite stores "decimal" columns as floating point, which can round money. Integers are exact; the API formats them back to two decimals.

**Why string IDs as primary keys?**
They are already unique and clean (checked in group 1), and readable in logs and URLs. Only `toy` needed a surrogate, because its source ID is not unique.

**How do you know the findings are right?**
Each finding in `data-quirks.md` has a count and a concrete example that can be checked against the CSVs, and the schema was test-loaded in memory with all constraints on, reproducing the expected counts.

**What's still open?**
Whether a supplier flag is global or per Finisher. It belongs to Phase 8's spec; the schema leaves room for either.
