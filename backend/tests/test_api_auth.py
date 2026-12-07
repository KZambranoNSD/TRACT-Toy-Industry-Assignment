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
