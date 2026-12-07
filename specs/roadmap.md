# Roadmap

Small vertical slices, in order. Each phase ends with something demoable and tested, and starts from a short spec in `specs/`.

| # | Phase | Done when |
| --- | --- | --- |
| 1 | **Scaffold:** backend and frontend skeletons, health endpoint, tooling | `uv run pytest` and `npm test` pass; the frontend calls the health endpoint |
| 2 | **Data discovery:** inspect the six CSVs, document quirks, define the normalized schema | Data quirks and schema are written down in `specs/` |
| 3 | **Import:** idempotent seed script loads CSVs into SQLite, deduplicating | Re-running the seed gives identical row counts; spot checks pass |
| 4 | **Auth:** seeded users per Finisher, login endpoint, token dependency | Valid login returns a token; protected routes reject missing or bad tokens |
| 5 | **Isolation:** all queries scoped by `finisher_id` | Tests prove a user cannot read or modify another Finisher's data |
| 6 | **Toy list:** `GET /toys` and UI with login screen | A logged-in user sees only their Finisher's toys |
| 7 | **Toy detail:** toy to parts to factories to suppliers relation view | Detail page shows the full chain for any toy, including quantities |
| 8 | **Flag supplier:** endpoint and UI action | Flagging persists and is visible on refresh |
| 9 | **Affected toys:** trace from flagged supplier through parts to toys | Each affected toy shows the path back to the flagged supplier |
| 10 | **Unflag and recall status:** unflag, plus order-halt and recall state per affected toy | Status changes are persisted and reflected in the trace view |
| 11 | **Exposure summary:** counts of affected toys, parts, and suppliers | Dashboard numbers match the trace view |
| 12 | **Search, filter, polish:** toy and supplier search, flagged filter, README setup and architecture sections | A fresh clone can be set up from the README alone |

## Open decisions carried forward

Raised in earlier phases; the named phase must settle each in its spec.

- **Phase 8: reseed vs. flags.** The seed drops and reloads every table (Phase 3). Once flags exist, a reseed would wipe them: keep flag tables out of the reseed, or accept and document the reset.
- **Phase 8: can SUP-038 be flagged?** `data-quirks.md` Q4 says yes; the Phase 5 rule (act only on suppliers in your own chain, via `get_supplier`) means no Finisher can.
- **Phase 8: prove "cannot modify" over HTTP.** Phase 5 covered writes only through `get_supplier`; the flag endpoint is the first write and needs its cross-Finisher test.
- **Phase 12: README architecture section.** Still a placeholder; reviewers read it, so it must not be squeezed out.
