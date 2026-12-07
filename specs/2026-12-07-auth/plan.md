# Plan: Phase 4 Auth

Work in order. Each group ends with its tests green (`uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`) and a commit. Read `requirements.md` before starting.

## 1. Settings and user model

1. Add `jwt_secret`, `token_ttl_minutes` (default 60) and `seed_password` to `Settings` in `app/config.py`.
2. Add the `User` model to `app/models.py`: `user_id` integer PK, unique `email`, `finisher_id` FK to `finisher` (indexed), `password_hash`; relationship to `Finisher`.
3. Tests: `create_all` creates the `user` table; a duplicate email and an unknown `finisher_id` are rejected.

## 2. Password hashing and user seeding

1. Create `app/auth.py` with `hash_password` (scrypt, random 16-byte salt, `scrypt$n$r$p$salt$hash` string) and `verify_password` (`hmac.compare_digest`).
2. Extend `seed()` to create one user per Finisher (`<finisher_id lowercased>@tract.local`, hashed `settings.seed_password`) in the same transaction, and add `user` to the row-count report.
3. Tests: hash and verify round-trip; a wrong password fails; two hashes of the same password differ; seeding the fixtures gives one user per Finisher with the expected emails; reseeding gives identical counts; the real-data test also asserts 8 users.

## 3. Tokens

1. `uv add pyjwt`.
2. In `app/auth.py`: `create_access_token(user_id)` (HS256, `sub`, `exp` from `token_ttl_minutes`) and `decode_access_token(token)` that raises one auth error on bad signature, malformed token, expired token or missing `sub`.
3. Tests: round-trip returns the user id; a token signed with another secret, a garbage string and an expired token each raise.

## 4. Login endpoint

1. Create `app/api/auth.py` with `POST /auth/login`: Pydantic `LoginRequest` (`email`, `password`) and `TokenResponse` (`access_token`, `token_type`); register the router in `app/main.py`.
2. Tests: valid credentials return 200 with a decodable token for the right user; wrong password and unknown email both return 401 with the same body.

## 5. Token dependency and `/auth/me`

1. In `app/auth.py`: `get_current_user` using `HTTPBearer`; decodes the token, loads the `User`, raises 401 with `WWW-Authenticate: Bearer` on any failure.
2. Add `GET /auth/me` returning `email` and `finisher_id` (Pydantic `MeResponse`).
3. Tests: with a valid token it returns the caller's email and Finisher; it returns 401 for no header, a malformed token, a token signed with another secret, an expired token, and a token whose user no longer exists.
4. Add the dev login (email pattern, default password, `TRACT_SEED_PASSWORD` and `TRACT_JWT_SECRET` overrides) to the root `README.md`.

## 6. Final verification and merge prep

1. Run everything in `validation.md`, including the curl walkthrough.
2. Confirm only PyJWT was added, no `.db`, `data/` content or real secret is committed, and `roadmap.md` is unchanged.
3. Open a PR from `phase-4-auth` to `main` after approval; do not push without it.
