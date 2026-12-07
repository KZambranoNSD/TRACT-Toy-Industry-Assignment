# Validation: Phase 8 Flag Supplier

Phase 8 is done and mergeable when every item below holds. This is the roadmap's done-when: flagging persists and is visible on refresh.

## Definition of done

- [ ] **Flag persists and shows on refresh:** `PUT /suppliers/{id}/flag` stores the flag with `flagged_at`, `flagged_by` and the note; a fresh `GET /suppliers` and `GET /toys/{id}` show it; flagging twice keeps the first flag.
- [ ] **Cannot modify across Finishers:** FIN-001 flagging SUP-004 (FIN-002 only), SUP-003 (no chain) or an unknown ID gets 404 and writes nothing; FIN-002 never sees FIN-001's flag on a shared supplier (SUP-001) in either read; no token gets 401; the route guardrail passes.
- [ ] **UI flag flow:** Flag, note, Confirm shows the "Flagged" badge on the Suppliers page; Cancel writes nothing; flagged suppliers are marked on the toy detail page; an API error is shown inline.
- [ ] **Reseed resets flags, reported:** a reseed reports how many flags it removed and leaves none; README and the Q4 note say so.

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

Done by the user in the browser. Claude seeds the database, starts both servers and hands over these steps.

1. Log in as FIN-001, open Suppliers, click Flag on SUP-004 (Aequs Works), type a note, click Cancel: nothing changes.
2. Flag it again with a note and Confirm: the row shows "Flagged" with today's date, your email and the note.
3. Refresh the page: the flag is still there.
4. Open `TOY-0092` (Comet Fort), which uses Aequs Works for 2 parts: its source lines and supplier summary mark Aequs Works "Flagged".
5. Check "Show all suppliers": SUP-038 has no Flag button.
6. Log out, log in as FIN-002: Aequs Works is not flagged for FIN-002.
7. Reseed from the terminal (`uv run python -m app.seed`): the report says 1 flag removed; after logging in again, nothing is flagged.

## Merge criteria

- [ ] No new dependencies: `pyproject.toml`, `uv.lock`, `package.json` and `package-lock.json` unchanged.
- [ ] Docs updated: README (flagging, reseed removes flags), `data-quirks.md` Q4, and the three settled Phase 8 items removed from `roadmap.md`'s open decisions. No progress marked in `roadmap.md`.
- [ ] No database file or `data/` content committed.
- [ ] PR opened from `phase-8-flag-supplier` to `main`, reviewed and merged by the author. Nothing is pushed without approval.

## Out of scope for validation

Unflag and recall status (Phase 10), the affected-toys trace (Phase 9), the flagged filter and search (Phase 12).
