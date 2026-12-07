# Requirements: Phase 7 Toy Detail

Roadmap phase 7. Branch: `phase-7-toy-detail`.

## Summary

A toy detail endpoint and page showing the full chain for one toy: toy -> parts (with quantities) -> part sources -> factories -> suppliers. This completes the assignment's first minimum item ("see toys and the relation between toys, parts, and suppliers") and is the view Phase 9 will trace affected toys back through. Roadmap done-when: the detail page shows the full chain for any toy, including quantities.

## Scope

### In scope

- **`get_toy_chain(session, finisher_id, toy_id)`** in `app/scoping.py`: the caller's toy with its chain eager-loaded, or `None` if missing or another Finisher's.
- **`GET /toys/{toy_id}`** (in `app/api/toys.py`): the toy's own fields plus `parts[]`, sorted by part ID. Each part has `part_id`, `name`, `quantity` and `sources[]`. Each source has `unit_cost_cents`, `factory` (`factory_id`, `name`, `city`, `country`) and `supplier` (`supplier_id`, `name`, `hq_country`). `city` can be `null` (Q3). 404 when `get_toy_chain` returns `None`.
- **Frontend:** `getToy(id)` in `client.ts`; a `/toys/:id` page with:
  - a header with code, name, price and units per year, and a back link to the toy list;
  - a parts table, one row per part (part ID, name, quantity), each source on its own line as "factory (city, country) -> supplier";
  - a supplier summary: the distinct suppliers this toy depends on, with country and how many of its parts each supplies;
  - "Toy not found" for a 404.
- **Toy list links:** each row's name links to `/toys/:id`.
- **README:** the "Use the app" section mentions the detail page.

### Out of scope

- Unit cost display and any parts-cost total (cost is in the API response but not shown; a total is ambiguous for dual-sourced parts).
- Links from the detail page to supplier pages or "which toys use this supplier" (Phase 9 trace).
- Flag state on suppliers (Phase 8).
- Search, sorting, collapsing sections (Phase 12).
- New dependencies.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Branch | `phase-7-toy-detail` from `origin/main` after the constitution sync | `phase-N-name` convention |
| API shape | Nested by part: `parts[].sources[]` with factory and supplier inside each source | Mirrors the schema; a dual-sourced part (Q2) shows both sources without repeating its quantity |
| Loading | `get_toy_chain` uses `selectinload` along `bom_lines -> part -> sources -> factory -> supplier` | A fixed handful of queries however many parts a toy has (18 to 50 on real data), instead of one per part and source |
| Scoping | The query filters on `Toy.finisher_id == finisher_id` first; everything else is reached from that toy | Chain data (parts, factories, suppliers) is only ever reached through the caller's own toy |
| Not found | Another Finisher's toy (including the other record of a shared `toy_code`, Q1) and an unknown id both return 404 | Phase 5: never reveal that another Finisher's record exists |
| Ordering | Parts by `part_id`; sources by `factory_id`; supplier summary by name | Stable, testable output |
| Unit cost | Returned by the API, not shown in the UI | User choice: cost is not part of this phase's page; returning it avoids changing the API shape later |
| Page layout | Parts table plus a supplier summary | User choice; the summary answers "which suppliers does this toy depend on", which Phase 9 builds on |
| Manual verification | Claude drives the browser (Claude in Chrome) and reports with screenshots | User choice |

## Context

- Phase 5 delivered `app/scoping.py` and the route guardrail; Phase 6 delivered `GET /toys`, the toy list page, `src/test/fakeApi.tsx` and the session handling (a 401 ends the session).
- Real data: each toy has 18 to 50 parts and reaches 15 to 37 distinct suppliers; 22 parts have two sources. `TOY-0092` exists for FIN-001 and FIN-004 (47 parts each; 29 suppliers for FIN-001's record). `PRT-0235` has two sources (FAC-0008 of SUP-002 and FAC-0104 of SUP-022) and is used by FIN-002's `TOY-0136` (48 parts, 32 suppliers) with quantity 3.
- Fixtures: `TOY-0001` (FIN-001 and FIN-002) contains dual-sourced `PRT-0002`; FIN-002's `TOY-0002` contains `PRT-0004` from the FIN-002-only supplier SUP-004; `FAC-0003` has no city (Q3).
- Open decisions carried in `roadmap.md` belong to Phases 8 and 12, not here.
