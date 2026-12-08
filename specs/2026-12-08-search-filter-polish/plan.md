# Plan: Phase 12 Search, Filter, Polish

Work in order. Each group ends with its checks green and a commit. Frontend groups: `npm test -- --run`, `npm run lint`, `npm run format:check`, `npm run build`. Read `requirements.md` before starting.

## 1. Toy search

1. Add a small `matches(query, ...fields)` helper to `src/format.ts`: trimmed, case-insensitive substring.
2. On `ToysPage`, a labelled search box bound to `?q=`; filter by code or name; caption "N of M toys" while filtering; "No matches" for zero.
3. Tests: code and name match regardless of case and surrounding spaces; the caption; "No matches"; opening `/toys?q=comet` starts filtered.

## 2. Supplier search and flagged filter

1. On `SuppliersPage`, move "Show all" to `?all=1`, add a search box (`?q=`, matching ID, name or country) and a "Flagged only" checkbox (`?flagged=1`).
2. Tests: search by ID, name and country; Flagged only alone and with Show all; the caption and "No matches"; opening a URL with all three starts filtered; existing Show all, Flag and Unflag tests still pass.

## 3. README setup

1. Rewrite Getting Started as one walkthrough from `git clone` to a logged-in browser, removing the "Work in progress" note.
2. Add "Reseed after pulling a new version" and "Running on other ports".
3. Describe the search boxes and Flagged only in "Use the app".

## 4. README architecture

1. Replace the TBD placeholder with: data model (Mermaid diagram), API, isolation (Mermaid diagram of a request), key decisions and trade-offs, and what was left out.
2. Remove the "README architecture section" item from `roadmap.md`'s open decisions.

## 5. Fresh-clone check and final verification

1. Clone the branch into the scratchpad, copy `data/` in, follow Getting Started literally on spare ports: `uv sync`, seed, start the API, `npm install`, start the frontend, run the `curl` examples, run all tests and checks.
2. Fix any README step that fails and repeat until the whole walkthrough passes; record the result for the PR.
3. Run everything in `validation.md`; confirm no new dependencies, no `.db` or `data/` content committed, no progress marked in `roadmap.md`.
4. Hand the README to the user for a read-through.
5. Open a PR from `phase-12-search-filter-polish` to `main` after approval; after the merge, tag `v1.0` on `main` once the user approves pushing the tag.
