# Plan: Phase 7 Toy Detail

Work in order. Each group ends with its tests green and a commit. Backend groups: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`. Frontend groups: `npm test -- --run`, `npm run lint`, `npm run format:check`, `npm run build`. Read `requirements.md` before starting.

## 1. Scoped chain query

1. Add `get_toy_chain(session, finisher_id, toy_id)` to `app/scoping.py`, eager-loading the chain with `selectinload`.
2. Tests (fixtures): FIN-001's `TOY-0001` returns two BOM lines with quantities 4 and 2, and `PRT-0002` has two sources (FAC-0002 of SUP-001, FAC-0003 of SUP-002); FIN-002's `TOY-0002` reaches SUP-004; FIN-001 gets `None` for both FIN-002 records and for an unknown id; walking the loaded chain issues no further queries.

## 2. `GET /toys/{toy_id}`

1. Add the endpoint and its nested Pydantic models (`ToyDetailOut`, `PartOut`, `SourceOut`, `FactoryOut`, `SupplierRefOut`) to `app/api/toys.py`, with the ordering from `requirements.md`.
2. Tests: the fixture chain over HTTP, including a `null` city (FAC-0003); 404 for the other Finisher's record of `TOY-0001`, for `TOY-0002` from FIN-001, and for an unknown id; 401 without a token; the route guardrail still passes.
3. Real-data test, skipped without `data/`: FIN-001's `TOY-0092` has 47 parts and 29 distinct suppliers; FIN-002's `TOY-0136` lists `PRT-0235` with quantity 3 and both sources (SUP-002, SUP-022).

## 3. Detail page

1. Add `ToyDetail` types and `getToy(id)` to `src/api/client.ts`.
2. Create `src/pages/ToyDetailPage.tsx`: header, back link, parts table with one line per source, supplier summary, loading, error and "Toy not found" states; route `/toys/:id` in `App.tsx`.
3. Tests: the parts table shows quantities and both sources of a dual-sourced part; the supplier summary lists distinct suppliers with part counts; a 404 shows "Toy not found"; the back link returns to the list.

## 4. Links from the toy list

1. Link each toy name on `ToysPage` to `/toys/:id`.
2. Tests: clicking a toy opens its detail page.

## 5. Final verification and merge prep

1. Update the root `README.md` "Use the app" section.
2. Run everything in `validation.md`; seed, start both servers and run the browser walkthrough with Claude in Chrome, with screenshots.
3. Confirm no new dependencies, no `.db` or `data/` content committed, and `roadmap.md` unchanged.
4. Open a PR from `phase-7-toy-detail` to `main` after approval; do not push without it.
