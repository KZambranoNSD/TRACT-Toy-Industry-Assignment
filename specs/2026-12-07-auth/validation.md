# Validation: Phase 4 Auth

Phase 4 is done and mergeable when every item below holds. This is the roadmap's done-when: a valid login returns a token, and protected routes reject missing or bad tokens.

## Definition of done

- [ ] The seed creates one user per Finisher (8 with the real data), and reseeding gives identical counts.
- [ ] `POST /auth/login` with a seeded email and the seed password returns 200 and a bearer token.
- [ ] `POST /auth/login` returns 401 with the same generic body for a wrong password and for an unknown email.
- [ ] `GET /auth/me` with a valid token returns the caller's `email` and `finisher_id`.
- [ ] `GET /auth/me` returns 401 with `WWW-Authenticate: Bearer` for each of: no `Authorization` header, a malformed token, a token signed with another secret, an expired token, and a valid token for a user that no longer exists.
- [ ] Passwords are stored only as scrypt hashes; no plain-text password is in the database.

## Automated checks

Run from a clean checkout after `uv sync` and `npm install`. Frontend commands need Node 22 (`frontend/.nvmrc`).

| Check | Command | Pass condition |
| --- | --- | --- |
| Backend tests | `cd backend && uv run pytest` | All pass, including every case above |
| Backend lint | `cd backend && uv run ruff check .` | No errors |
| Backend format | `cd backend && uv run ruff format --check .` | No files would change |
| Frontend tests | `cd frontend && npm test -- --run` | All pass (no regressions) |
| Frontend lint | `cd frontend && npm run lint` | No errors |

## Manual verification

1. **Seed:** from `backend/`, run `uv run python -m app.seed`. The report includes `user 8`.
2. **Start the API:** `uv run uvicorn app.main:app --reload`.
3. **Log in:** `curl -s -X POST localhost:8000/auth/login -H 'Content-Type: application/json' -d '{"email":"fin-001@tract.local","password":"<seed password>"}'` returns `{"access_token": "...", "token_type": "bearer"}`.
4. **Call the protected route:** `curl -s localhost:8000/auth/me -H "Authorization: Bearer <token>"` returns `fin-001@tract.local` and `FIN-001`.
5. **Rejections:** the same call without the header, and with the last character of the token changed, both return 401.
6. **Wrong password:** step 3 with a wrong password returns 401.

## Merge criteria

- [ ] Only `pyjwt` added to `pyproject.toml` and `uv.lock`.
- [ ] No database file, `data/` content or real secret committed; the JWT secret and seed password come from settings.
- [ ] Root `README.md` documents the dev login and the `TRACT_SEED_PASSWORD` and `TRACT_JWT_SECRET` overrides.
- [ ] `roadmap.md` unchanged.
- [ ] PR opened from `phase-4-auth` to `main`, reviewed and merged by the author. Nothing is pushed without approval.

## Out of scope for validation

Scoping data queries by `finisher_id` and the cross-Finisher isolation tests (Phase 5); the login screen (Phase 6).
