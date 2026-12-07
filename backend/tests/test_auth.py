from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.auth import (
    AuthError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.config import settings


def test_hash_and_verify_round_trip():
    stored = hash_password("correct horse")

    assert stored.startswith("scrypt$")
    assert "correct horse" not in stored
    assert verify_password("correct horse", stored)


def test_wrong_password_fails():
    assert not verify_password("wrong", hash_password("correct horse"))


def test_same_password_gets_a_different_salt():
    assert hash_password("correct horse") != hash_password("correct horse")


def test_malformed_stored_hash_fails():
    assert not verify_password("anything", "not-a-hash")
    assert not verify_password("anything", "bcrypt$1$2$3$00$00")


def test_token_round_trip_returns_user_id():
    assert decode_access_token(create_access_token(42)) == 42


def test_token_signed_with_another_secret_is_rejected():
    token = jwt.encode(
        {"sub": "42", "exp": datetime.now(UTC) + timedelta(minutes=5)},
        "another-secret-that-is-at-least-32-bytes",
        algorithm="HS256",
    )
    with pytest.raises(AuthError):
        decode_access_token(token)


@pytest.mark.parametrize("token", ["", "garbage", "a.b.c"])
def test_malformed_token_is_rejected(token):
    with pytest.raises(AuthError):
        decode_access_token(token)


def test_expired_token_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "token_ttl_minutes", -1)
    token = create_access_token(42)

    with pytest.raises(AuthError):
        decode_access_token(token)


@pytest.mark.parametrize(
    "claims",
    [
        {},  # No sub.
        {"sub": "not-a-number"},
    ],
)
def test_token_without_a_valid_subject_is_rejected(claims):
    claims = claims | {"exp": datetime.now(UTC) + timedelta(minutes=5)}
    token = jwt.encode(claims, settings.jwt_secret, algorithm="HS256")
    with pytest.raises(AuthError):
        decode_access_token(token)


def test_token_without_expiry_is_rejected():
    token = jwt.encode({"sub": "42"}, settings.jwt_secret, algorithm="HS256")
    with pytest.raises(AuthError):
        decode_access_token(token)
