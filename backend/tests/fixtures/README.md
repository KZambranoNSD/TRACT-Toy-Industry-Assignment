# Test fixtures

`valid/` holds six tiny hand-made CSVs with the same headers as `data/`. Each quirk from `specs/2026-12-07-data-discovery/data-quirks.md` appears at least once:

| Quirk | Where |
| --- | --- |
| Q1 toy under two Finishers | `TOY-0001` for FIN-001 and FIN-002 |
| Q2 dual-sourced part | `PRT-0002` at FAC-0002 (SUP-001) and FAC-0003 (SUP-002) |
| Q3 empty address and city | `FAC-0003` |
| Q4 supplier with no factories | `SUP-003` |
| Q5 factory with no parts | `FAC-0004` |
| Q6 shared factory name | `FAC-0001` and `FAC-0002` |
| Q7 same name, supplier and factory, different part | `PRT-0001` and `PRT-0003` |
| Q8 money without trailing zero | `4.4`, `39.5` |

For isolation tests (`specs/2026-12-07-isolation/`), `SUP-004` (factory `FAC-0005`, part `PRT-0004`) is used only by FIN-002's `TOY-0002`, so FIN-002 reaches a supplier FIN-001 does not. SUP-001 and SUP-002 are in both Finishers' chains; SUP-003 is in neither.

Expected counts after seeding: finisher 2, user 2, supplier 4, factory 5, part 4, part_source 5, toy 3, bom_line 7 (TOY-0001's two lines copied to both of its records, plus TOY-0002's three).

Failure cases are built in the tests by copying `valid/` and breaking one value.
