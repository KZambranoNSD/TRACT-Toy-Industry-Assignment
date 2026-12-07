# Data Quirks

Findings from inspecting the six source CSVs in `data/` (gitignored). Row counts exclude the header. Each finding has a count and an example. Resolution rules are added in plan group 4; until then they read "TBD".

Status: groups 1 to 3 (structure and keys, relationships and orphans, duplicates and formats) done. Resolution rules (group 4) are pending.

## Structural summary

All six files share the same basic shape, so there is nothing to special-case when reading them:

- Encoding: valid UTF-8, no BOM (non-ASCII characters exist, e.g. the em dash in factory names).
- Delimiter: comma. No ragged rows (every row has exactly the header's column count).
- Line endings: CRLF in all files. `factories.csv` has no trailing newline; the others do.
- No leading or trailing whitespace in any value, and no whitespace-only values.
- ID formats are consistent within each column: `FIN-999`, `SUP-999`, `FAC-9999`, `TOY-9999`, `PRT-9999`.

| File | Rows | Distinct primary keys | Key |
| --- | --- | --- | --- |
| `finishers.csv` | 8 | 8 | `finisher_id` |
| `suppliers.csv` | 50 | 50 | `supplier_id` |
| `factories.csv` | 232 | 232 | `factory_id` |
| `toys.csv` | 305 | **300** | `toy_id` |
| `parts.csv` | 422 | **400** | `part_id` |
| `bill_of_materials.csv` | 10463 | 10463 | `(toy_id, part_id)` |

## Quirk index (group 1)

| # | File | Quirk | Count | Resolution |
| --- | --- | --- | --- | --- |
| Q1 | `toys.csv` | `toy_id` repeated with conflicting data | 5 keys, 5 extra rows | TBD |
| Q2 | `parts.csv` | `part_id` repeated with conflicting data | 22 keys, 22 extra rows | TBD |
| Q3 | `factories.csv` | Empty `address_line` and `city` | 6 rows | TBD |
| Q4 | `suppliers.csv` | Supplier with no factories and no parts (SUP-038) | 1 supplier | TBD |
| Q5 | `factories.csv` | Factories that no part references | 46 of 232 | TBD |
| Q6 | `factories.csv` | Factory names shared by different factory IDs | 26 names, 53 rows | TBD |
| Q7 | `parts.csv` | Same part name, supplier and factory under different `part_id` | 21 groups | TBD |
| Q8 | `toys.csv`, `parts.csv` | Prices and costs written without trailing zeros | 34 prices, 48 costs | TBD |

Group 2 also quantified how far Q1 and Q2 reach into the bill of materials (see Relationships). Group 3 characterizes them further (see Duplicates and formats).

## finishers.csv

Columns: `finisher_id`, `finisher_name`, `hq_country`. 8 rows, 8 distinct IDs and names, 4 distinct countries. No empty values.

No quirks found at the structural level.

## suppliers.csv

Columns: `supplier_id`, `supplier_name`, `hq_country`. 50 rows, 50 distinct IDs and names, 11 distinct countries. No empty values.

No quirks found at the structural level.

## factories.csv

Columns: `factory_id`, `supplier_id`, `factory_name`, `address_line`, `city`, `country`. 232 rows, 232 distinct IDs. References 49 of the 50 suppliers (checked properly in group 2). 12 distinct countries: China 42, India 36, Malaysia 24, Vietnam 23, Indonesia 17, Bangladesh 15, Philippines 15, Mexico 14, Thailand 13, Poland 13, Brazil 11, Turkey 9. `factory_name` has 205 distinct values across 232 rows (names are not unique; see group 3).

### Q3: empty address and city

6 rows have both `address_line` and `city` empty (the two always go together); `factory_id`, `supplier_id`, `factory_name` and `country` are always present.

Example: `FAC-0032,SUP-007,Pacific Components — Shenzhen Plant,,,China`. Others: FAC-0035, FAC-0037, FAC-0131, FAC-0135, FAC-0197.

Resolution: TBD.

## toys.csv

Columns: `toy_id`, `toy_name`, `finisher_id`, `retail_price_usd`, `units_per_year`. 305 rows, **300 distinct `toy_id`**. 300 distinct names, 8 distinct finishers. No empty values. `retail_price_usd` ranges 5.32 to 89.48 (decimals, all positive); `units_per_year` ranges 25195 to 3998685 (integers, all positive).

### Q1: repeated `toy_id` with conflicting data

5 `toy_id` values appear twice (305 rows - 300 distinct = 5 extra). None of the pairs are identical rows. The name matches, but `finisher_id`, `retail_price_usd` and `units_per_year` differ, so the same toy appears to belong to two different Finishers.

| toy_id | Row A | Row B |
| --- | --- | --- |
| TOY-0092 | Comet Fort, FIN-001, 12.27, 860078 | Comet Fort, FIN-004, 12.36, 1879122 |
| TOY-0036 | Harvest Cottage, FIN-008, 11.94, 3990473 | Harvest Cottage, FIN-004, 12.34, 2371792 |
| TOY-0028 | Pixel Camp, FIN-008, 17.59, 171266 | Pixel Camp, FIN-004, 17.27, 2202434 |

The other two keys are TOY-0270 and TOY-0108. This matters for isolation (a toy must belong to exactly one Finisher) and for the bill of materials, which references toys by `toy_id` only.

Resolution: TBD.

## parts.csv

Columns: `part_id`, `part_name`, `supplier_id`, `factory_id`, `unit_cost_usd`. 422 rows, **400 distinct `part_id`**. 18 distinct part names, 49 distinct suppliers, 186 distinct factories. No empty values. `unit_cost_usd` ranges 0.07 to 7.42 (decimals, all positive).

### Q2: repeated `part_id` with conflicting data

22 `part_id` values appear twice (422 - 400 = 22 extra rows). None of the pairs are identical rows. The name matches, but `supplier_id`, `factory_id` and `unit_cost_usd` differ, so the same part appears to be made by two different suppliers and factories.

| part_id | Row A | Row B |
| --- | --- | --- |
| PRT-0235 | LED array, SUP-022, FAC-0104, 4.4 | LED array, SUP-002, FAC-0008, 4.18 |
| PRT-0196 | electronic module, SUP-016, FAC-0074, 3.09 | electronic module, SUP-015, FAC-0067, 2.59 |
| PRT-0168 | wheel, SUP-014, FAC-0064, 3.66 | wheel, SUP-005, FAC-0022, 3.03 |

This directly affects the trace from a flagged supplier through parts to toys: which supplier a part belongs to changes the set of affected toys. Whether the second row is a dual-sourcing record or a data error is a judgment call for group 4.

Resolution: TBD.

## bill_of_materials.csv

Columns: `toy_id`, `part_id`, `quantity`. 10463 rows, 10463 distinct `(toy_id, part_id)` pairs, so no repeated pairs. References 300 distinct toys and 400 distinct parts. `quantity` is always an integer from 1 to 12 (12 distinct values), never empty, zero or negative.

No quirks found at the structural level. Whether the referenced toys and parts exist is checked in group 2; note that the bill of materials references the 300 distinct IDs that Q1 and Q2 make ambiguous.

## Relationships (group 2)

Checked every reference by looking each foreign key up in the referenced file's set of IDs (the duplicated keys of Q1 and Q2 still resolve, since the ID exists).

| Reference | Rows checked | Unresolved |
| --- | --- | --- |
| `toys.finisher_id` to `finishers` | 305 | 0 |
| `factories.supplier_id` to `suppliers` | 232 | 0 |
| `parts.supplier_id` to `suppliers` | 422 | 0 |
| `parts.factory_id` to `factories` | 422 | 0 |
| `bill_of_materials.toy_id` to `toys` | 10463 | 0 |
| `bill_of_materials.part_id` to `parts` | 10463 | 0 |

No dangling references anywhere.

**Part, factory and supplier agree.** For all 422 `parts` rows, the factory's `supplier_id` equals the part's `supplier_id` (0 mismatches). Factory names also start with their supplier's name in all 232 rows (e.g. "Orient Components — Bien Hoa Plant" for Orient Components). So `part -> factory -> supplier` is consistent, and a part's `supplier_id` is redundant with its factory's supplier. The consistency holds for both rows of each Q2 duplicate, which means each duplicate pair is a different supplier, not a bad factory link.

**Coverage.** Every finisher has at least one toy. Every toy has parts (18 to 50 per toy) and every part is used by at least one toy, so there are no toys without parts and no unused parts.

### Q4: supplier with no factories and no parts

1 of 50 suppliers, `SUP-038`, has no factory in `factories.csv` and no part in `parts.csv`. It is a valid row, but it can never be traced to a toy: flagging it would show zero affected toys. The other 49 suppliers have both.

Resolution: TBD.

### Q5: factories with no parts

46 of the 232 factories are not referenced by any row in `parts.csv` (186 distinct factories are). They are valid rows and every one belongs to a known supplier. A flagged supplier's factories are still shown in the relation view, but some factories will list no parts.

Resolution: TBD.

### Reach of Q1 and Q2 into the bill of materials

The bill of materials references toys and parts by ID alone, so it cannot say which of the two duplicate rows it means.

- Q1: all 5 duplicated toys are used in the bill of materials, in 185 rows. Each of these toys has two different Finishers on record, so which Finisher owns those parts lists is undefined.
- Q2: 576 bill-of-materials rows reference one of the 22 duplicated parts, and 269 of the 300 toys use at least one of them. So the Q2 decision (which supplier a part belongs to) changes the trace for nearly 90% of toys, and has to be settled in group 4 before the schema is final.

## Duplicates and formats (group 3)

### Repeated keys (Q1, Q2) in detail

- Q1 (`toys.csv`): in all 5 pairs the `toy_name` is identical and the `finisher_id` always differs. The pairs: TOY-0092 (FIN-001, FIN-004), TOY-0036 (FIN-008, FIN-004), TOY-0028 (FIN-008, FIN-004), TOY-0270 (FIN-008, FIN-002), TOY-0108 (FIN-007, FIN-006). `retail_price_usd` and `units_per_year` also differ.
- Q2 (`parts.csv`): in all 22 pairs the `part_name` is identical, while `supplier_id` and `factory_id` always differ. `unit_cost_usd` differs by 0.01 to 1.31. No pair is an exact duplicate row.

So these are not byte-for-byte duplicates that can be dropped safely. Each pair holds two plausible but conflicting records for one ID.

### Names across distinct IDs

Compared names after case-folding and stripping punctuation and accents, to catch near-matches as well as exact ones.

| File | Name column | Collisions across distinct IDs |
| --- | --- | --- |
| `finishers.csv` | `finisher_name` | 0 |
| `suppliers.csv` | `supplier_name` | 0 |
| `toys.csv` | `toy_name` | 0 (outside the Q1 pairs) |
| `factories.csv` | `factory_name` | **26 names** (see Q6) |

Exact and normalized comparisons found the same sets, so there is no case or whitespace variation hiding duplicates.

### Q6: factory names shared by different factory IDs

26 factory names occur more than once (25 appear twice, 1 appears three times), covering 53 of 232 rows. Examples: `Everstar Group — Penang Plant` is both FAC-0012 and FAC-0014; `Aequs Works — Katowice Plant` is FAC-0018 and FAC-0019. No two factories share an address, and the addresses in the pairs differ (e.g. FAC-0012 `269 Lorong Kilang` vs FAC-0014 `159 Lorong Kilang`), so these look like separate plants that happen to share a name. 41 of the 53 rows are referenced by parts, so both factories of a pair carry parts. 2 of the 53 rows are among the empty-address factories of Q3, so they cannot be told apart by address.

The name is therefore not an identifier. Anything that displays a factory should also show its ID or address.

Resolution: TBD.

### Q7: same part name, supplier and factory under different `part_id`

21 groups (16 of 2, 4 of 3, 1 of 4) of rows share `part_name`, `supplier_id` and `factory_id` but have different `part_id` and different `unit_cost_usd`. Example: PRT-0094 (4.49), PRT-0264 (5.03), PRT-0181 (5.79) share one name, supplier and factory. Only 18 distinct part names exist across 400 parts (e.g. `wheel` 28, `electronic module` 31), so `part_name` is a generic category, not an identity, and a supplier's factory can plausibly make several variants. Every part in these groups is used in the bill of materials, and 3 of the groups involve a Q2 duplicated `part_id`.

Not necessarily a defect. Treated as distinct parts unless group 4 decides otherwise.

Resolution: TBD.

### Bill of materials

Re-checked after the group 1 findings: 0 repeated `(toy_id, part_id)` pairs and no zero, negative, or non-integer quantities. `quantity` is spread evenly across 1 to 12 (808 to 932 rows per value), with no outliers or placeholder values.

### Formats

- **Q8, trailing zeros dropped:** `retail_price_usd` has 271 values with 2 decimals and 34 with 1 (e.g. `39.5`); `unit_cost_usd` has 374 with 2 decimals and 48 with 1 (e.g. `4.4`). Nothing exceeds 2 decimals and every value matches `digits[.d|.dd]`. The number is correct but the text is not a fixed-width money format, so the importer should parse to a decimal or integer cents, not store text.
- **Integers:** all `units_per_year` and `quantity` values are plain positive integers.
- **Non-ASCII:** the only non-ASCII character in any file is the em dash `—`, present in all 232 `factory_name` values as the separator in `<Supplier name> — <City> Plant` (every name starts with its supplier's name, see Relationships). The importer must read files as UTF-8.
- **Quotes, tabs, semicolons, pipes, double spaces:** none in any file.
- **Countries and cities:** no spelling variants in `hq_country`, `country` or `city` (finisher HQ 4 values, supplier HQ 11, factory country 12, city 17 plus empty). No city appears in more than one country.
- **Part names:** 18 values, consistently lowercase except `LED array` (an acronym, a single spelling).
- **Not a quirk:** 219 of 232 factories are in a different country than their supplier's HQ, which is normal for a global supply chain and needs no handling.
