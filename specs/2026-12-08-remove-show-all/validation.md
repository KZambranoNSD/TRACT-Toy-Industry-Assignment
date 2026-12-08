# Validation: Remove "Show all suppliers"

## Definition of done

- [ ] `GET /suppliers` returns only the caller's chain, with or without `?all=true`, for both Finishers; no response contains `in_my_chain`.
- [ ] The Suppliers page has no "Show all suppliers" checkbox, no "In your toys" column and no "Not in your toys" text; Search and Flagged only still work.
- [ ] The mission and `docs/PROJECT.md` no longer describe a view-all option; `docs/PROJECT.md` clones from `Toy-Industry-Assignment`.

## Automated checks

| Check | Command |
| --- | --- |
| Backend | `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .` |
| Frontend | `cd frontend && npm test -- --run && npm run lint && npm run format:check && npm run build` |

## Merge criteria

- [ ] No new dependencies; no database file committed; no progress marked in `roadmap.md`.
- [ ] `git grep` finds no `include_all`, `in_my_chain`, `Show all` or `?all=` outside earlier phase specs.
- [ ] PR merged by the author; `v1.1.0` tagged after, pushed only with approval.
