"""Password hashing, access tokens and the current-user dependency.

Decisions are in specs/2026-12-07-auth/requirements.md.
"""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from functools import cache
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_session
from app.models import User

JWT_ALGORITHM = "HS256"

# scrypt cost parameters, OWASP's recommended minimum (N=2^17, r=8, p=1).
# They are stored with each hash, so they can be raised later without
# breaking existing hashes.
SCRYPT_N = 2**17
SCRYPT_R = 8
SCRYPT_P = 1
SALT_BYTES = 16


def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    # scrypt needs about 128 * n * r bytes; allow twice that.
    return hashlib.scrypt(
        password.encode(), salt=salt, n=n, r=r, p=p, maxmem=256 * n * r
    )


def hash_password(password: str) -> str:
    """Return `scrypt$n$r$p$salt$hash`, salt and hash in hex."""
    salt = secrets.token_bytes(SALT_BYTES)
    digest = _scrypt(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a stored hash in constant time."""
    try:
        scheme, n, r, p, salt, digest = stored.split("$")
        if scheme != "scrypt":
            return False
        candidate = _scrypt(password, bytes.fromhex(salt), int(n), int(r), int(p))
    except ValueError:
        return False
    return hmac.compare_digest(candidate, bytes.fromhex(digest))


class AuthError(Exception):
    """A token is missing, malformed, wrongly signed, expired or incomplete."""


def create_access_token(user_id: int) -> str:
    """Sign a token whose subject is the user id, valid for token_ttl_minutes."""
    expires = datetime.now(UTC) + timedelta(minutes=settings.token_ttl_minutes)
    claims = {"sub": str(user_id), "exp": expires}
    return jwt.encode(claims, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> int:
    """Return the user id in a valid token, or raise AuthError."""
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[JWT_ALGORITHM],  # Pinned: never trust the token's header.
            options={"require": ["sub", "exp"]},
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as error:
        raise AuthError(str(error)) from error


@cache
def _dummy_hash() -> str:
    """A real hash to check against when the email is unknown (see authenticate)."""
    return hash_password(secrets.token_hex(16))


def authenticate(session: Session, email: str, password: str) -> User | None:
    """Return the user for these credentials, or None.

    An unknown email still runs one scrypt check, so the response time does not
    reveal which emails exist.
    """
    user = session.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        verify_password(password, _dummy_hash())
        return None
    return user if verify_password(password, user.password_hash) else None


# auto_error=False: we raise our own 401 so every failure looks the same.
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: Annotated[Session, Depends(get_session)],
) -> User:
    """FastAPI dependency: the user the bearer token belongs to, or a 401.

    The user is loaded from the database, so a token for a user that no
    longer exists (for example after a reseed) is rejected.
    """
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        user_id = decode_access_token(credentials.credentials)
    except AuthError as error:
        raise unauthorized from error
    user = session.get(User, user_id)
    if user is None:
        raise unauthorized
    return user


def get_current_finisher_id(
    user: Annotated[User, Depends(get_current_user)],
) -> str:
    """FastAPI dependency: the caller's Finisher, the scope of every data query.

    It comes only from the database-loaded user, never from the token claims,
    a path or a query parameter (specs/2026-12-07-isolation).
    """
    return user.finisher_id


CurrentFinisherId = Annotated[str, Depends(get_current_finisher_id)]
