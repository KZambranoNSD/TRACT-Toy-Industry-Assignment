from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy.orm import Session

from app.auth import decode_access_token
from app.config import settings
from app.models import User

EMAIL = "fin-001@tract.local"


def login(client, email: str = EMAIL, password: str | None = None):
    password = settings.seed_password if password is None else password
    return client.post("/auth/login", json={"email": email, "password": password})


def test_login_returns_token_for_the_right_user(client, seeded_engine):
    response = login(client)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"

    with Session(seeded_engine) as session:
        user = session.get(User, decode_access_token(body["access_token"]))
        assert user.email == EMAIL


def test_login_ignores_email_case_and_whitespace(client):
    assert login(client, email="  FIN-001@Tract.Local ").status_code == 200


@pytest.mark.parametrize(
    ("email", "password"),
    [
        (EMAIL, "wrong-password"),
        ("nobody@tract.local", None),
    ],
    ids=["wrong password", "unknown email"],
)
def test_bad_credentials_get_the_same_401(client, email, password):
    response = login(client, email=email, password=password)

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password"}
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_requires_email_and_password(client):
    assert client.post("/auth/login", json={"email": EMAIL}).status_code == 422


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def token_for(client, email: str = EMAIL) -> str:
    return login(client, email=email).json()["access_token"]


def test_me_returns_the_callers_email_and_finisher(client):
    response = client.get("/auth/me", headers=bearer(token_for(client)))

    assert response.status_code == 200
    assert response.json() == {"email": EMAIL, "finisher_id": "FIN-001"}


def test_me_returns_the_other_finisher_for_its_own_user(client):
    token = token_for(client, email="fin-002@tract.local")
    response = client.get("/auth/me", headers=bearer(token))

    assert response.json()["finisher_id"] == "FIN-002"


def assert_unauthorized(response) -> None:
    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_rejects_missing_header(client):
    assert_unauthorized(client.get("/auth/me"))


@pytest.mark.parametrize("header", ["Bearer", "Bearer not-a-jwt", "Basic abc"])
def test_me_rejects_malformed_header_or_token(client, header):
    assert_unauthorized(client.get("/auth/me", headers={"Authorization": header}))


def test_me_rejects_token_signed_with_another_secret(client):
    token = jwt.encode(
        {"sub": "1", "exp": datetime.now(UTC) + timedelta(minutes=5)},
        "another-secret-that-is-at-least-32-bytes",
        algorithm="HS256",
    )
    assert_unauthorized(client.get("/auth/me", headers=bearer(token)))


def test_me_rejects_expired_token(client, monkeypatch):
    monkeypatch.setattr(settings, "token_ttl_minutes", -1)
    token = token_for(client)

    assert_unauthorized(client.get("/auth/me", headers=bearer(token)))


def test_me_rejects_token_for_a_user_that_no_longer_exists(client, seeded_engine):
    token = token_for(client)
    with Session(seeded_engine) as session:
        session.delete(session.get(User, decode_access_token(token)))
        session.commit()

    assert_unauthorized(client.get("/auth/me", headers=bearer(token)))


def test_finisher_comes_from_the_user_not_the_request(client):
    response = client.get(
        "/auth/me",
        params={"finisher_id": "FIN-002"},
        headers=bearer(token_for(client)) | {"X-Finisher-Id": "FIN-002"},
    )

    assert response.json()["finisher_id"] == "FIN-001"


def test_finisher_headers_fixture_signs_in_both_finishers(client, finisher_headers):
    for finisher_id, headers in finisher_headers.items():
        response = client.get("/auth/me", headers=headers)
        assert response.json()["finisher_id"] == finisher_id
