# Validation: Phase 12 Search, Filter, Polish

Phase 12 is done and mergeable when every item below holds. This is the roadmap's done-when: a fresh clone can be set up from the README alone.

## Definition of done

- [ ] **Fresh clone works:** a clone of the branch, with `data/` copied in, set up by following Getting Started literally (install, seed, both servers, the `curl` examples, all tests and checks) succeeds at every step. The run is recorded in the PR.
- [ ] **Search and filter work:** toy search and supplier search match as specified; Flagged only works alone and with Show all; the caption shows "N of M" while filtering and "No matches" for zero; the filters are in the URL and survive a refresh.
- [ ] **Architecture explained:** the README covers the data model, the API, the isolation approach, key decisions and trade-offs, and what was left out, with the two Mermaid diagrams; the TBD placeholder and the "Work in progress" note are gone.
- [ ] **Roadmap open decision closed:** the "README architecture section" item is removed from `roadmap.md`.

## Automated checks

Run from a clean checkout after `uv sync` and `npm install`. Frontend commands need Node 22 (`frontend/.nvmrc`).

| Check | Command | Pass condition |
| --- | --- | --- |
| Backend tests | `cd backend && uv run pytest` | All pass |
| Backend lint | `cd backend && uv run ruff check .` | No errors |
| Backend format | `cd backend && uv run ruff format --check .` | No files would change |
| Frontend tests | `cd frontend && npm test -- --run` | All pass |
| Frontend lint | `cd frontend && npm run lint` | No errors |
| Frontend format | `cd frontend && npm run format:check` | No files would change |
| Frontend build | `cd frontend && npm run build` | Type-check and build succeed |

## Manual verification

No browser click-through: the user chose automated tests only. The user reads the README top to bottom before merging.

## Merge criteria

- [ ] No new dependencies: `pyproject.toml`, `uv.lock`, `package.json` and `package-lock.json` unchanged.
- [ ] README read through by the user.
- [ ] No progress marked in `roadmap.md` (only the open decision removed); no database file or `data/` content committed.
- [ ] PR opened from `phase-12-search-filter-polish` to `main`, reviewed and merged by the author. Nothing is pushed without approval.
- [ ] After the merge, `v1.0` tagged on `main`; the tag is pushed only with approval.

## Out of scope for validation

Filters on Affected toys or Summary, server-side search, accent-insensitive matching.
