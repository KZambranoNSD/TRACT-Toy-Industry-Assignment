# Requirements: Phase 12 Search, Filter, Polish

Roadmap phase 12, the last. Branch: `phase-12-search-filter-polish`.

## Summary

A Finisher can search its toys and suppliers and show only flagged suppliers. The README becomes complete: a setup walkthrough that works from a fresh clone, and an architecture section explaining the data model, the API, the isolation approach and the decisions behind them. Roadmap done-when: a fresh clone can be set up from the README alone.

## Scope

### In scope

- **Toy search** (Toys page): a search box matching toy code or name.
- **Supplier search and flagged filter** (Suppliers page): a search box matching supplier ID, name or country, and a "Flagged only" checkbox. Both combine with "Show all suppliers".
- **Matching:** trimmed, case-insensitive substring. The table caption shows "N of M toys" (or suppliers) while filtering; zero matches shows "No matches" instead of an empty table.
- **Filtering runs in the browser**, on the lists the pages already load. No API changes.
- **Filter state in the URL:** `?q=` on Toys; `?q=`, `?flagged=1` and `?all=1` on Suppliers (the existing "Show all" moves from component state to the URL too, so all three behave the same). A refresh or a shared link keeps the filter.
- **README, Getting Started:** a complete walkthrough from `git clone` to a logged-in browser. It replaces the "Work in progress" note and adds:
  - Reseed after pulling a new version: tables are created only on seed, so an older database lacks newer tables (found in Phase 11).
  - Running on other ports: `TRACT_CORS_ORIGIN` and `VITE_API_URL` when 8000 or 5173 are taken.
- **README, Architecture and Decisions:** replaces the TBD placeholder.
  - Data model: the normalized tables and the trace path, with a Mermaid diagram.
  - API: the endpoints and their conventions (404 for anything outside the caller's data, 204 on unflag).
  - Isolation: the `CurrentFinisherId` dependency, `app/scoping.py`, the route guardrail and the cross-Finisher tests, with a Mermaid diagram of a request's path.
  - Key decisions and trade-offs, and what was left out and why.
- **Fresh-clone check:** clone the branch into the scratchpad, copy `data/` in, follow Getting Started literally (install, seed, both servers on spare ports, the `curl` examples, all tests and checks), and fix every step that fails. The result is recorded in the PR.
- **Roadmap:** remove the "README architecture section" item from "Open decisions carried forward".

### Out of scope

- Search or filters on Affected toys or Summary, and a status filter.
- Server-side search or new query parameters.
- Accent-insensitive matching.
- A section on the AI-assisted, spec-driven process.
- Manual browser verification: automated tests only for this phase.
- New dependencies.

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Feature name | `search-filter-polish`: branch `phase-12-search-filter-polish`, folder `specs/2026-12-08-search-filter-polish/` | Matches the roadmap item |
| Features | Toy search; supplier search with a "Flagged only" checkbox | User choice. The roadmap's search and flagged filter, nothing more |
| Where filtering runs | In the browser | User choice. Each Finisher has 35 to 42 toys and 49 to 50 suppliers; no API change means no new isolation surface |
| Matching | Trimmed, case-insensitive substring | User choice. Finds codes by prefix ("toy-00") and names by any part |
| Filter state | In the URL, including "Show all" | Survives a refresh and can be linked; one mechanism for all three controls |
| Architecture style | Prose plus two Mermaid diagrams | User choice. GitHub renders Mermaid without a dependency |
| Fresh-clone check | Every README command, end to end, on spare ports | User choice. The done-when; ports 8000 and 5173 may be taken on the machine running the check |
| Verification | Automated tests, the scripted fresh-clone check, and the user's read-through of the README | User choice |
| Release | Tag `v1.0` on `main` after the merge | User choice. Marks the submitted version; pushing the tag needs approval like any push |

## Context

- Toys page: `GET /toys` (Phase 6). Suppliers page: `GET /suppliers?all=` with Flag and Unflag (Phases 6, 8, 10); its "Show all" is component state today.
- React Router's `useSearchParams` is already available; no new dependency.
- The roadmap's last open decision: the architecture section must not be squeezed out. The plan puts it in its own group, before the fresh-clone check.
- On this machine, port 8000 is used by another process, so the running dev API is on 8001; the README must cover overriding ports.
