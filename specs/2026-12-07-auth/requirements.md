# Requirements: Phase 4 Auth

Roadmap phase 4. Branch: `phase-4-auth`.

## Summary

Seeded users, one per Finisher, can log in and receive a signed JWT; a FastAPI dependency turns that token back into the calling `User`. Roadmap done-when: a valid login returns a token, and protected routes reject missing or bad tokens.

## Scope

### In scope

- A `user` table (`app/models.py`): `user_id` (integer PK), `email` (unique), `finisher_id` (FK to `finisher`, indexed), `password_hash`.
- User seeding in `app/seed.py`: one user per Finisher, created in the same transaction as the rest of the seed, so a reseed rebuilds them.
- Password hashing with stdlib `hashlib.scrypt` and a random per-user salt; verification with `hmac.compare_digest`.
- Token creation and verification with PyJWT (HS256), in a new `app/auth.py`.
- `POST /auth/login` (JSON body `{email, password}`) returning `{access_token, token_type: "bearer"}`, in a new router `app/api/auth.py`.
- `get_current_user` dependency (HTTP Bearer) that verifies the token and loads the `User` from the database.
- `GET /auth/me` returning the caller's `email` and `finisher_id`: the protected route that proves the dependency works.
- Settings: `jwt_secret`, `token_ttl_minutes` (default 60) and `seed_password`, all overridable as `TRACT_` environment variables.
- README: the dev login (email pattern, default password) and how to override it.

### Out of scope

- Login screen, token storage and any frontend change (Phase 6). This includes adding `POST` to the CORS `allow_methods`, which Phase 6 needs.
- Scoping queries by `finisher_id` and the cross-Finisher isolation tests (Phase 5).
- Sign up, password reset, refresh tokens, logout or token revocation, roles, multiple users per Finisher (mission.md out of scope).
- Rate limiting and account lockout.
- Preserving users across reseeds; they are reference data, rebuilt from `finishers.csv` and settings.
- New dependencies beyond PyJWT. No `python-multipart` (login takes JSON, not an OAuth2 form).

## Decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Branch | `phase-4-auth` from `origin/main` after the Phase 3 merge | `phase-N-name` convention |
| JWT library | PyJWT, HS256 | tech-stack.md names JWT; PyJWT is small, maintained and does one thing |
| Password hashing | stdlib `hashlib.scrypt`, 16-byte random salt, stored as one string with its parameters (`scrypt$n$r$p$salt$hash`) | A memory-hard KDF with no new dependency; parameters stored with the hash so they can change later |
| Users | One per Finisher, email `<finisher_id lowercased>@tract.local` (e.g. `fin-001@tract.local`) | mission.md: each user belongs to exactly one Finisher; seeded, no sign up |
| Seed password | Shared, from `TRACT_SEED_PASSWORD`; the dev default is documented in the README | Demo-friendly; no plain-text credentials in a committed CSV |
| JWT secret | `TRACT_JWT_SECRET`; the default is a clearly-named dev value, documented as must-override outside local dev | CLAUDE.md: no hardcoded config. Deployment is out of scope (mission.md) |
| Token claims | `sub` = `user_id` (as a string), `exp` = now + `token_ttl_minutes` (default 60) | Minimal claims; the Finisher is looked up, not trusted from the token |
| Dependency | `get_current_user` verifies the token and loads the `User` from the DB; a missing user is a 401 | A token for a user removed by a reseed stops working. Phase 5 builds the `finisher_id` dependency on top of it |
| Auth scheme | FastAPI `HTTPBearer` | Works with plain JSON login and still shows an Authorize button in `/docs` |
| Login body | JSON `{email, password}` (Pydantic model) | Avoids `python-multipart`; matches how the frontend will call it |
| Failure responses | 401 for every auth failure, with `WWW-Authenticate: Bearer`. Login uses one generic message for unknown email and wrong password | Does not reveal which emails exist |
| Layout | `app/auth.py` (hashing, tokens, dependency) and `app/api/auth.py` (router) | Routers live in `app/api/` (CLAUDE.md); one flat module for the auth logic |

## Context

- Phase 3 delivered the seed (`uv run python -m app.seed`), which drops and recreates all tables in one transaction. The `user` table joins that flow; the seed report gains a `user` count (8 with the real data).
- `schema.md` (Phase 2) defines the seven data tables; the `user` table is defined here, not there.
- `app/config.py` already uses `pydantic-settings` with the `TRACT_` prefix; tests override settings the same way as in Phase 3 (`conftest.py`).
- tech-stack.md: "Signed token (JWT). Simple login; users seeded from `finishers.csv`, no sign up or roles", and "One FastAPI dependency resolves the caller's `finisher_id`". This phase adds the user half; Phase 5 adds the `finisher_id` half.
- Mission principles that apply: "Isolation is enforced by the API", "Deliberate small scope", "Defensible choices".
