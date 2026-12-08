"""GET /affected-toys: the caller's toys that reach a supplier it flagged.

Fixtures in tests/fixtures/README.md; real-data values in
specs/2026-12-07-affected-toys/requirements.md.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_session, make_engine
from app.main import app
from app.models import Toy, ToyStatus
from app.seed import seed

REAL_DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def toy_id(engine, toy_code: str, finisher_id: str) -> int:
    with Session(engine) as session:
        return session.scalar(
            select(Toy.id).where(
                Toy.toy_code == toy_code, Toy.finisher_id == finisher_id
            )
        )


def flag(client, headers, supplier_id: str, note: str | None = None) -> dict:
    response = client.put(
        f"/suppliers/{supplier_id}/flag", headers=headers, json={"note": note}
    )
    assert response.status_code == 200
    return response.json()


def affected(client, headers) -> list[dict]:
    response = client.get("/affected-toys", headers=headers)
    assert response.status_code == 200
    return response.json()


def summary(body: list[dict]) -> dict[str, list[tuple]]:
    """toy_code -> [(part_id, quantity, factory_id, supplier_id, alternatives)]."""
    return {
        toy["toy_code"]: [
            (
                path["part"]["part_id"],
                path["part"]["quantity"],
                path["factory"]["factory_id"],
                path["supplier"]["supplier_id"],
                [alt["supplier_id"] for alt in path["alternatives"]],
            )
            for path in toy["paths"]
        ]
        for toy in body
    }


def test_no_flags_means_an_empty_list(client, finisher_headers):
    assert affected(client, finisher_headers["FIN-001"]) == []


def test_returns_every_path_with_its_details(client, finisher_headers, seeded_engine):
    headers = finisher_headers["FIN-001"]
    sup1_flag = flag(client, headers, "SUP-001", note="Audit found minors")

    orient = {
        "supplier_id": "SUP-001",
        "name": "Orient Components",
        "hq_country": "Poland",
        "flag": sup1_flag,
    }
    assert affected(client, headers) == [
        {
            "id": toy_id(seeded_engine, "TOY-0001", "FIN-001"),
            "toy_code": "TOY-0001",
            "name": "Comet Fort",
            "paths": [
                {
                    "part": {"part_id": "PRT-0001", "name": "wheel", "quantity": 4},
                    "factory": {
                        "factory_id": "FAC-0001",
                        "name": "Orient Components — Rayong Plant",
                        "city": "Rayong",
                        "country": "Thailand",
                    },
                    "supplier": orient,
                    "alternatives": [],
                },
                {
                    "part": {
                        "part_id": "PRT-0002",
                        "name": "LED array",
                        "quantity": 2,
                    },
                    "factory": {
                        "factory_id": "FAC-0002",
                        "name": "Orient Components — Rayong Plant",
                        "city": "Rayong",
                        "country": "Thailand",
                    },
                    "supplier": orient,
                    # Dual-sourced (Q2): the unflagged supplier is noted.
                    "alternatives": [
                        {"supplier_id": "SUP-002", "name": "Keyuan Works"}
                    ],
                },
            ],
            # No status set yet: orders are halted (the default).
            "status": "orders_halted",
            "status_updated_at": None,
            "status_updated_by": None,
        }
    ]


def test_each_finisher_sees_only_its_own_flags_and_toys(client, finisher_headers):
    fin1, fin2 = finisher_headers["FIN-001"], finisher_headers["FIN-002"]

    # FIN-002 also owns a TOY-0001 record that uses SUP-001 (Q1).
    flag(client, fin1, "SUP-001")
    assert affected(client, fin2) == []

    flag(client, fin2, "SUP-004")
    assert summary(affected(client, fin2)) == {
        "TOY-0002": [("PRT-0004", 3, "FAC-0005", "SUP-004", [])]
    }
    assert set(summary(affected(client, fin1))) == {"TOY-0001"}


def test_affected_toys_require_a_token(client):
    response = client.get("/affected-toys")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_real_data_spot_check(tmp_path):
    """FIN-001 flagging Aequs Works (SUP-004): 13 toys through 18 paths."""
    if not REAL_DATA_DIR.is_dir():
        pytest.skip("data/ is not present")
    engine = make_engine(f"sqlite:///{tmp_path / 'real.db'}")
    seed(REAL_DATA_DIR, engine)

    def get_real_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_real_session
    try:
        client = TestClient(app)
        token = client.post(
            "/auth/login",
            json={"email": "fin-001@tract.local", "password": settings.seed_password},
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        flag(client, headers, "SUP-004")

        body = summary(affected(client, headers))
    finally:
        app.dependency_overrides.clear()

    assert len(body) == 13
    assert sum(len(paths) for paths in body.values()) == 18
    assert body["TOY-0092"] == [
        ("PRT-0033", 8, "FAC-0018", "SUP-004", []),
        ("PRT-0249", 6, "FAC-0019", "SUP-004", []),
    ]


# PUT /affected-toys/{id}/status (specs/2026-12-07-unflag-recall).


def put_status(client, headers, toy: int, status: str):
    return client.put(
        f"/affected-toys/{toy}/status", headers=headers, json={"status": status}
    )


def status_rows(seeded_engine) -> int:
    with Session(seeded_engine) as session:
        return session.scalar(select(func.count()).select_from(ToyStatus))


@pytest.mark.parametrize("status", ["recall_in_progress", "recalled", "orders_halted"])
def test_status_persists_and_shows_in_the_trace(
    client, finisher_headers, seeded_engine, status
):
    headers = finisher_headers["FIN-001"]
    toy = toy_id(seeded_engine, "TOY-0001", "FIN-001")
    flag(client, headers, "SUP-001")
    before = datetime.now(UTC)

    response = put_status(client, headers, toy, status)

    assert response.status_code == 200
    saved = response.json()
    assert saved["status"] == status
    assert saved["updated_by"] == "fin-001@tract.local"
    assert datetime.fromisoformat(saved["updated_at"]) >= before
    [row] = affected(client, headers)
    assert (
        row["status"],
        row["status_updated_at"],
        row["status_updated_by"],
    ) == (status, saved["updated_at"], saved["updated_by"])


def test_status_can_move_back(client, finisher_headers, seeded_engine):
    headers = finisher_headers["FIN-001"]
    toy = toy_id(seeded_engine, "TOY-0001", "FIN-001")
    flag(client, headers, "SUP-001")

    put_status(client, headers, toy, "recalled")
    response = put_status(client, headers, toy, "recall_in_progress")

    assert response.status_code == 200
    assert affected(client, headers)[0]["status"] == "recall_in_progress"
    assert status_rows(seeded_engine) == 1


@pytest.mark.parametrize(
    "toy_code, finisher_id",
    [
        ("TOY-0002", "FIN-002"),  # Another Finisher's affected toy.
        ("TOY-0001", "FIN-002"),  # Same code, FIN-002's record (Q1).
    ],
)
def test_cannot_set_status_of_another_finishers_toy(
    client, finisher_headers, seeded_engine, toy_code, finisher_id
):
    fin1 = finisher_headers["FIN-001"]
    flag(client, fin1, "SUP-001")
    flag(client, finisher_headers["FIN-002"], "SUP-001")
    flag(client, finisher_headers["FIN-002"], "SUP-004")
    other = toy_id(seeded_engine, toy_code, finisher_id)

    response = put_status(client, fin1, other, "recalled")

    assert response.status_code == 404
    assert response.json() == {"detail": "Toy not found"}
    assert status_rows(seeded_engine) == 0


def test_cannot_set_status_of_an_unaffected_or_unknown_toy(
    client, finisher_headers, seeded_engine
):
    headers = finisher_headers["FIN-001"]
    own = toy_id(seeded_engine, "TOY-0001", "FIN-001")

    # Nothing flagged: the own toy is not affected.
    assert put_status(client, headers, own, "recalled").status_code == 404
    assert put_status(client, headers, 999_999, "recalled").status_code == 404
    assert status_rows(seeded_engine) == 0


def test_other_finisher_never_sees_your_status(client, finisher_headers, seeded_engine):
    fin1, fin2 = finisher_headers["FIN-001"], finisher_headers["FIN-002"]
    flag(client, fin1, "SUP-001")
    flag(client, fin2, "SUP-001")
    put_status(client, fin1, toy_id(seeded_engine, "TOY-0001", "FIN-001"), "recalled")

    fin2_toy = next(t for t in affected(client, fin2) if t["toy_code"] == "TOY-0001")
    assert fin2_toy["status"] == "orders_halted"
    assert fin2_toy["status_updated_by"] is None


def test_unknown_status_is_rejected(client, finisher_headers, seeded_engine):
    headers = finisher_headers["FIN-001"]
    flag(client, headers, "SUP-001")
    toy = toy_id(seeded_engine, "TOY-0001", "FIN-001")

    assert put_status(client, headers, toy, "shipped").status_code == 422
    assert status_rows(seeded_engine) == 0


def test_status_requires_a_token(client, seeded_engine):
    toy = toy_id(seeded_engine, "TOY-0001", "FIN-001")

    response = client.put(f"/affected-toys/{toy}/status", json={"status": "recalled"})

    assert response.status_code == 401
    assert status_rows(seeded_engine) == 0


def test_cors_preflight_allows_status_put(client):
    response = client.options(
        "/affected-toys/1/status",
        headers={
            "Origin": settings.cors_origin,
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        },
    )

    assert response.status_code == 200
    assert "PUT" in response.headers["access-control-allow-methods"]
