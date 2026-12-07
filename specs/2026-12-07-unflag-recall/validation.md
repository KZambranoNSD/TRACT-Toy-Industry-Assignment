# Validation: Phase 10 Unflag and Recall Status

Phase 10 is done and mergeable when every item below holds. This is the roadmap's done-when: status changes are persisted and reflected in the trace view.

## Definition of done

- [ ] **Status persists and shows:** setting a toy's status (any of the three, in any order) persists; `GET /affected-toys` and the Affected toys page show it after a refetch, with who and when; an affected toy with no status set shows "Orders halted".
- [ ] **Unflag cleans up:** unflagging removes the flag and the status of every toy no longer affected; a toy still affected by another of the caller's flags keeps its status; flagging again starts at "Orders halted".
- [ ] **Isolation proven:** FIN-001 cannot unflag FIN-002's flag, nor set the status of FIN-002's toys or of its own unaffected toys (404, nothing written); FIN-002 never sees FIN-001's statuses; no token gets 401; the route guardrail passes.
- [ ] **Browser preflight covered:** CORS preflight tests pass for `DELETE /suppliers/{id}/flag` and `PUT /affected-toys/{id}/status`.
- [ ] **UI:** Unflag with inline Confirm and Cancel on the Suppliers page; a status dropdown per toy on the Affected toys page; errors shown inline; other pages update without a reload.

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

None required for this phase: the user chose automated tests only.

## Merge criteria

- [ ] No new dependencies: `pyproject.toml`, `uv.lock`, `package.json` and `package-lock.json` unchanged.
- [ ] README updated: unflagging and its cleanup, the statuses, and that a reseed removes statuses too.
- [ ] Editing a flag's note recorded as out of scope in this spec; Phase 8's spec left untouched.
- [ ] No progress marked in `roadmap.md`; no database file or `data/` content committed.
- [ ] PR opened from `phase-10-unflag-recall` to `main`, reviewed and merged by the author. Nothing is pushed without approval.

## Out of scope for validation

Editing a flag's note, status history, exposure counts (Phase 11), filtering and search (Phase 12).
