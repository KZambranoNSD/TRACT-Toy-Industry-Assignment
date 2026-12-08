"""GET /exposure-summary: the numbers must match the affected-toys trace.

Fixtures in tests/fixtures/README.md; real-data values in
specs/2026-12-08-exposure-summary/requirements.md.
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
STATUSES = ("orders_halted", "recall_in_progress", "recalled")
AFFECTED_KEYS = ("affected_toys", "affected_parts", "flagged_suppliers", "by_status")


def toy_id(engine, toy_code: str, finisher_id: str) -> int:
    with Session(engine) as session:
        return session.scalar(
            select(Toy.id).where(
                Toy.toy_code == toy_code, Toy.finisher_id == finisher_id
            )
        )


def summary(client, headers) -> dict:
    response = client.get("/exposure-summary", headers=headers)
    assert response.status_code == 200
    return response.json()


def from_trace(client, headers) -> dict:
    """The affected numbers, counted independently from GET /affected-toys."""
    toys = client.get("/affected-toys", headers=headers).json()
    paths = [path for toy in toys for path in toy["paths"]]
    return {
        "affected_toys": len(toys),
        "affected_parts": len({p["part"]["part_id"] for p in paths}),
        "flagged_suppliers": len({p["supplier"]["supplier_id"] for p in paths}),
        "by_status": {s: sum(t["status"] == s for t in toys) for s in STATUSES},
    }


def affected_part(body: dict) -> dict:
    return {key: body[key] for key in AFFECTED_KEYS}


def test_nothing_flagged_is_zero_with_real_totals(client, finisher_headers):
    assert summary(client, finisher_headers["FIN-001"]) == {
        "affected_toys": 0,
        "total_toys": 1,
        "affected_parts": 0,
        "total_parts": 2,
        "flagged_suppliers": 0,
        "total_suppliers": 2,
        "by_status": {"orders_halted": 0, "recall_in_progress": 0, "recalled": 0},
    }


def test_summary_matches_the_trace_in_every_state(
    client, finisher_headers, seeded_engine
):
    fin1, fin2 = finisher_headers["FIN-001"], finisher_headers["FIN-002"]
    fin2_toy2 = toy_id(seeded_engine, "TOY-0002", "FIN-002")

    def check() -> None:
        for headers in (fin1, fin2):
            assert affected_part(summary(client, headers)) == from_trace(
                client, headers
            )

    check()  # Nothing flagged.
    client.put("/suppliers/SUP-001/flag", headers=fin1, json={})
    check()  # One flag.
    client.put("/suppliers/SUP-002/flag", headers=fin1, json={})
    check()  # Two flags on one dual-sourced part.
    client.put("/suppliers/SUP-001/flag", headers=fin2, json={})
    check()  # A part (PRT-0002) in two affected toys.
    client.put(
        f"/affected-toys/{fin2_toy2}/status",
        headers=fin2,
        json={"status": "recalled"},
    )
    check()  # A status set.
    client.delete("/suppliers/SUP-001/flag", headers=fin1)
    check()  # After an unflag.

    # The states above really were exercised, not all zero.
    assert affected_part(summary(client, fin2)) == {
        "affected_toys": 2,
        "affected_parts": 3,
        "flagged_suppliers": 1,
        "by_status": {"orders_halted": 1, "recall_in_progress": 0, "recalled": 1},
    }


def test_each_finisher_counts_only_its_own(client, finisher_headers, seeded_engine):
    fin1 = finisher_headers["FIN-001"]
    client.put("/suppliers/SUP-001/flag", headers=fin1, json={})
    toy = toy_id(seeded_engine, "TOY-0001", "FIN-001")
    client.put(
        f"/affected-toys/{toy}/status", headers=fin1, json={"status": "recalled"}
    )

    fin2 = summary(client, finisher_headers["FIN-002"])

    assert (fin2["affected_toys"], fin2["total_toys"]) == (0, 2)
    assert fin2["by_status"]["recalled"] == 0


def test_summary_requires_a_token(client):
    response = client.get("/exposure-summary")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_real_data_spot_check(tmp_path):
    """FIN-001 flagging Aequs Works (SUP-004): 13/36 toys, 7/381 parts, 1/49."""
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
        client.put("/suppliers/SUP-004/flag", headers=headers, json={})

        body = summary(client, headers)
        trace = from_trace(client, headers)
    finally:
        app.dependency_overrides.clear()

    assert body == {
        "affected_toys": 13,
        "total_toys": 36,
        "affected_parts": 7,
        "total_parts": 381,
        "flagged_suppliers": 1,
        "total_suppliers": 49,
        "by_status": {"orders_halted": 13, "recall_in_progress": 0, "recalled": 0},
    }
    assert affected_part(body) == trace
