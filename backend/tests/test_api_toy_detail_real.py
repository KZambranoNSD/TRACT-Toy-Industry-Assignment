"""GET /toys/{id} on the real data/, skipped when data/ is absent.

Kept in its own module: its module-scoped dependency override must not
interleave with the function-scoped `client` fixture, whose teardown clears
all overrides. Values from specs/2026-12-07-toy-detail/requirements.md.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_session, make_engine
from app.main import app
from app.models import Toy
from app.seed import seed

REAL_DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def toy_id(engine, toy_code: str, finisher_id: str) -> int:
    with Session(engine) as session:
        return session.scalar(
            select(Toy.id).where(
                Toy.toy_code == toy_code, Toy.finisher_id == finisher_id
            )
        )


@pytest.fixture(scope="module")
def real_client(tmp_path_factory):
    """A client on the real data/, seeded once for this module."""
    if not REAL_DATA_DIR.is_dir():
        pytest.skip("data/ is not present")
    engine = make_engine(f"sqlite:///{tmp_path_factory.mktemp('real') / 'real.db'}")
    seed(REAL_DATA_DIR, engine)

    def get_real_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_real_session
    client = TestClient(app)
    yield client, engine
    app.dependency_overrides.clear()


def real_get(real_client, finisher_id: str, toy_code: str) -> dict:
    client, engine = real_client
    login = client.post(
        "/auth/login",
        json={
            "email": f"{finisher_id.lower()}@tract.local",
            "password": settings.seed_password,
        },
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    response = client.get(
        f"/toys/{toy_id(engine, toy_code, finisher_id)}", headers=headers
    )
    assert response.status_code == 200
    return response.json()


def test_real_data_toy_0092_chain(real_client):
    body = real_get(real_client, "FIN-001", "TOY-0092")

    suppliers = {
        source["supplier"]["supplier_id"]
        for part in body["parts"]
        for source in part["sources"]
    }
    assert len(body["parts"]) == 47
    assert len(suppliers) == 29


def test_real_data_dual_sourced_part_in_toy_0136(real_client):
    body = real_get(real_client, "FIN-002", "TOY-0136")

    (part,) = [p for p in body["parts"] if p["part_id"] == "PRT-0235"]
    assert part["quantity"] == 3
    assert [
        (s["factory"]["factory_id"], s["supplier"]["supplier_id"])
        for s in part["sources"]
    ] == [
        ("FAC-0008", "SUP-002"),
        ("FAC-0104", "SUP-022"),
    ]
