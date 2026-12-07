"""GET /toys/{id}: the full chain for one of the caller's toys.

Fixtures in tests/fixtures/README.md; real-data values in
specs/2026-12-07-toy-detail/requirements.md.
"""

from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Toy

REAL_DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def toy_id(engine, toy_code: str, finisher_id: str) -> int:
    with Session(engine) as session:
        return session.scalar(
            select(Toy.id).where(
                Toy.toy_code == toy_code, Toy.finisher_id == finisher_id
            )
        )


def test_returns_the_full_chain(client, finisher_headers, seeded_engine):
    own = toy_id(seeded_engine, "TOY-0001", "FIN-001")
    response = client.get(f"/toys/{own}", headers=finisher_headers["FIN-001"])

    assert response.status_code == 200
    body = response.json()
    assert (body["id"], body["toy_code"], body["name"]) == (
        own,
        "TOY-0001",
        "Comet Fort",
    )
    assert body["retail_price_cents"] == 1227
    assert [(p["part_id"], p["quantity"]) for p in body["parts"]] == [
        ("PRT-0001", 4),
        ("PRT-0002", 2),
    ]

    dual = body["parts"][1]
    assert dual["name"] == "LED array"
    assert dual["sources"] == [
        {
            "unit_cost_cents": 215,
            "factory": {
                "factory_id": "FAC-0002",
                "name": "Orient Components — Rayong Plant",
                "city": "Rayong",
                "country": "Thailand",
            },
            "supplier": {
                "supplier_id": "SUP-001",
                "name": "Orient Components",
                "hq_country": "Poland",
                "flag": None,
            },
        },
        {
            "unit_cost_cents": 205,
            "factory": {
                "factory_id": "FAC-0003",
                "name": "Keyuan Works — Noida Plant",
                "city": None,  # Q3: empty in the CSV.
                "country": "India",
            },
            "supplier": {
                "supplier_id": "SUP-002",
                "name": "Keyuan Works",
                "hq_country": "India",
                "flag": None,
            },
        },
    ]


@pytest.mark.parametrize("toy_code", ["TOY-0001", "TOY-0002"])
def test_other_finishers_toy_is_not_found(
    client, finisher_headers, seeded_engine, toy_code
):
    # TOY-0001 is the same code under both Finishers (Q1): still another record.
    other = toy_id(seeded_engine, toy_code, "FIN-002")
    response = client.get(f"/toys/{other}", headers=finisher_headers["FIN-001"])

    assert response.status_code == 404
    assert response.json() == {"detail": "Toy not found"}


def test_unknown_toy_is_not_found_the_same_way(client, finisher_headers):
    response = client.get("/toys/999999", headers=finisher_headers["FIN-001"])

    assert response.status_code == 404
    assert response.json() == {"detail": "Toy not found"}


def test_toy_detail_requires_a_token(client, seeded_engine):
    own = toy_id(seeded_engine, "TOY-0001", "FIN-001")
    response = client.get(f"/toys/{own}")

    assert response.status_code == 401
