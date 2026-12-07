# Normalized Schema

The relational model the Phase 3 importer loads into SQLite (SQLAlchemy 2.x, tables created on seed, no migrations). It applies the resolution rules in `data-quirks.md`. This document is the source of truth for the Phase 3 models.

Scope: the six source CSVs only. Users and login (Phase 4), supplier flags (Phase 8) and recall status (Phase 10) add their own tables in those phases; see "Extension points".

## Design choices

| Choice | Decision | Why |
| --- | --- | --- |
| Primary keys | Source IDs (`FIN-001`, `SUP-001`, `FAC-0001`, `PRT-0001`) are the primary keys, except for `toy` | They are unique, stable and readable in logs and URLs; a surrogate would add a mapping for no gain |
| `toy` key | Integer surrogate `id`, source ID kept as `toy_code`, unique on `(toy_code, finisher_id)` | Q1: a `toy_id` can belong to two Finishers, so it cannot be the key |
| Part sources | `part` holds identity and name; `part_source` holds supplier factory and cost | Q2: one part can be made by several suppliers |
| Supplier of a part | Derived through `part_source.factory_id -> factory.supplier_id`; `parts.supplier_id` is not stored | Group 2 showed it always equals the factory's supplier, so storing it would be redundant. The importer checks it and fails on a mismatch |
| Bill of materials | One row per toy record, so Q1 toys each get their own copy of the shared parts list | Each Finisher owns its rows outright, which keeps isolation a simple `finisher_id` filter |
| Money | Integer cents | Q8: exact in SQLite, which has no true decimal type |
| Missing values | Only `factory.address_line` and `factory.city` are nullable | Q3; every other source column was always populated |

## Tables

Types are given as SQLAlchemy types. All `String` columns are `NOT NULL` unless marked nullable.

### finisher

| Column | Type | Constraints | Source |
| --- | --- | --- | --- |
| `finisher_id` | String | PK | `finishers.finisher_id` |
| `name` | String | NOT NULL, UNIQUE | `finishers.finisher_name` |
| `hq_country` | String | NOT NULL | `finishers.hq_country` |

### supplier

| Column | Type | Constraints | Source |
| --- | --- | --- | --- |
| `supplier_id` | String | PK | `suppliers.supplier_id` |
| `name` | String | NOT NULL, UNIQUE | `suppliers.supplier_name` |
| `hq_country` | String | NOT NULL | `suppliers.hq_country` |

### factory

| Column | Type | Constraints | Source |
| --- | --- | --- | --- |
| `factory_id` | String | PK | `factories.factory_id` |
| `supplier_id` | String | NOT NULL, FK `supplier.supplier_id`, indexed | `factories.supplier_id` |
| `name` | String | NOT NULL (not unique, Q6) | `factories.factory_name` |
| `address_line` | String | nullable (Q3) | `factories.address_line`, empty to NULL |
| `city` | String | nullable (Q3) | `factories.city`, empty to NULL |
| `country` | String | NOT NULL | `factories.country` |

### part

| Column | Type | Constraints | Source |
| --- | --- | --- | --- |
| `part_id` | String | PK | `parts.part_id` (distinct values) |
| `name` | String | NOT NULL (not unique, Q7) | `parts.part_name` |

### part_source

One row per `parts.csv` row (Q2).

| Column | Type | Constraints | Source |
| --- | --- | --- | --- |
| `id` | Integer | PK, autoincrement | surrogate |
| `part_id` | String | NOT NULL, FK `part.part_id`, indexed | `parts.part_id` |
| `factory_id` | String | NOT NULL, FK `factory.factory_id`, indexed | `parts.factory_id` |
| `unit_cost_cents` | Integer | NOT NULL, CHECK `> 0` | `parts.unit_cost_usd`, via `Decimal` to cents (Q8) |

Unique on `(part_id, factory_id)`.

### toy

One row per `toys.csv` row (Q1).

| Column | Type | Constraints | Source |
| --- | --- | --- | --- |
| `id` | Integer | PK, autoincrement | surrogate |
| `toy_code` | String | NOT NULL | `toys.toy_id` |
| `finisher_id` | String | NOT NULL, FK `finisher.finisher_id`, indexed | `toys.finisher_id` |
| `name` | String | NOT NULL | `toys.toy_name` |
| `retail_price_cents` | Integer | NOT NULL, CHECK `> 0` | `toys.retail_price_usd`, via `Decimal` to cents (Q8) |
| `units_per_year` | Integer | NOT NULL, CHECK `> 0` | `toys.units_per_year` |

Unique on `(toy_code, finisher_id)`.

### bom_line

| Column | Type | Constraints | Source |
| --- | --- | --- | --- |
| `toy_id` | Integer | PK part, FK `toy.id` | `bill_of_materials.toy_id`, expanded to every toy record with that `toy_code` |
| `part_id` | String | PK part, FK `part.part_id`, indexed | `bill_of_materials.part_id` |
| `quantity` | Integer | NOT NULL, CHECK `> 0` | `bill_of_materials.quantity` |

Primary key `(toy_id, part_id)`.

## CSV to table mapping

Every source column is either stored or explicitly dropped.

| CSV column | Destination |
| --- | --- |
| `finishers.finisher_id`, `finisher_name`, `hq_country` | `finisher.finisher_id`, `name`, `hq_country` |
| `suppliers.supplier_id`, `supplier_name`, `hq_country` | `supplier.supplier_id`, `name`, `hq_country` |
| `factories.factory_id`, `supplier_id`, `factory_name`, `country` | `factory.factory_id`, `supplier_id`, `name`, `country` |
| `factories.address_line`, `city` | `factory.address_line`, `city` (empty to NULL) |
| `toys.toy_id` | `toy.toy_code` |
| `toys.toy_name`, `finisher_id`, `units_per_year` | `toy.name`, `finisher_id`, `units_per_year` |
| `toys.retail_price_usd` | `toy.retail_price_cents` |
| `parts.part_id` | `part.part_id` and `part_source.part_id` |
| `parts.part_name` | `part.name` (identical within each Q2 pair) |
| `parts.factory_id` | `part_source.factory_id` |
| `parts.unit_cost_usd` | `part_source.unit_cost_cents` |
| `parts.supplier_id` | **Dropped**: derived via `factory.supplier_id`. The importer verifies they match |
| `bill_of_materials.toy_id` | `bom_line.toy_id`, resolved to each `toy.id` with that `toy_code` |
| `bill_of_materials.part_id`, `quantity` | `bom_line.part_id`, `quantity` |

## Expected row counts after import

| Table | Rows | Derivation |
| --- | --- | --- |
| `finisher` | 8 | one per CSV row |
| `supplier` | 50 | one per CSV row |
| `factory` | 232 | one per CSV row |
| `part` | 400 | distinct `part_id` |
| `part_source` | 422 | one per `parts.csv` row |
| `toy` | 305 | one per `toys.csv` row |
| `bom_line` | 10648 | 10463 CSV rows + 185 extra copies for the 5 Q1 toys |

Phase 3 can use these as its spot checks: re-running the seed must reproduce them exactly.

## Isolation

`toy.finisher_id` is the only link from a Finisher to the data. Suppliers, factories and parts are shared reference data, reached by a Finisher only through its own toys:

```
finisher -> toy -> bom_line -> part -> part_source -> factory -> supplier
```

- **Toy list and detail:** filter `toy.finisher_id = :caller`. The detail chain follows the path above from that toy.
- **Affected toys for a supplier:** toys with `finisher_id = :caller` that have a `bom_line` whose part has a `part_source` whose factory's `supplier_id` is the flagged supplier. The matching `part_source` and factory are the trace back to the supplier.
- **Exposure counts:** distinct affected toys, parts and suppliers within that same filtered set.

Every toy-derived query therefore starts from a single `finisher_id` filter, which the Phase 5 dependency applies. Because Q1 toys are separate records per Finisher, no row is shared between two Finishers.

## Extension points (later phases)

- **Phase 4, auth:** a `user` table with a `finisher_id` FK.
- **Phase 8, flag supplier:** a flag table referencing `supplier.supplier_id`. Whether a flag is global or per Finisher is decided in that phase's spec.
- **Phase 10, recall status:** order-halt and recall state per affected toy, referencing `toy.id`.

## ER diagram

```mermaid
erDiagram
    finisher ||--o{ toy : owns
    toy ||--|{ bom_line : "made of"
    part ||--o{ bom_line : "used in"
    part ||--|{ part_source : "sourced as"
    factory ||--o{ part_source : makes
    supplier ||--o{ factory : operates

    finisher {
        string finisher_id PK
        string name UK
        string hq_country
    }
    supplier {
        string supplier_id PK
        string name UK
        string hq_country
    }
    factory {
        string factory_id PK
        string supplier_id FK
        string name
        string address_line "nullable"
        string city "nullable"
        string country
    }
    part {
        string part_id PK
        string name
    }
    part_source {
        int id PK
        string part_id FK
        string factory_id FK
        int unit_cost_cents
    }
    toy {
        int id PK
        string toy_code
        string finisher_id FK
        string name
        int retail_price_cents
        int units_per_year
    }
    bom_line {
        int toy_id PK, FK
        string part_id PK, FK
        int quantity
    }
```

The `supplier ||--o{ factory` cardinality allows zero factories for SUP-038 (Q4), and `factory ||--o{ part_source` allows the 46 factories without parts (Q5). Every toy has at least one `bom_line` and every part at least one `part_source`, matching the group 2 coverage findings.
