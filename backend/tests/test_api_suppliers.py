"""GET /suppliers, its view-all toggle (?all=true) and PUT /suppliers/{id}/flag.

SUP-001 and SUP-002 are in both Finishers' chains, SUP-004 in FIN-002's only,
SUP-003 in neither (tests/fixtures/README.md).
"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import RecallStatus, SupplierFlag, Toy, ToyStatus


def suppliers(client, headers, **params) -> dict[str, bool]:
    response = client.get("/suppliers", headers=headers, params=params)
    assert response.status_code == 200
    return {s["supplier_id"]: s["in_my_chain"] for s in response.json()}


def test_default_lists_only_own_chain(client, finisher_headers):
    assert suppliers(client, finisher_headers["FIN-001"]) == {
        "SUP-001": True,
        "SUP-002": True,
    }
    assert suppliers(client, finisher_headers["FIN-002"]) == {
        "SUP-001": True,
        "SUP-002": True,
        "SUP-004": True,
    }


def test_view_all_lists_every_supplier_marked_for_the_caller(client, finisher_headers):
    assert suppliers(client, finisher_headers["FIN-001"], all="true") == {
        "SUP-001": True,
        "SUP-002": True,
        "SUP-003": False,
        "SUP-004": False,
    }
    assert suppliers(client, finisher_headers["FIN-002"], all="true") == {
        "SUP-001": True,
        "SUP-002": True,
        "SUP-003": False,
        "SUP-004": True,
    }


def test_all_false_is_the_default(client, finisher_headers):
    headers = finisher_headers["FIN-001"]
    assert suppliers(client, headers, all="false") == suppliers(client, headers)


def test_supplier_fields(client, finisher_headers):
    response = client.get("/suppliers", headers=finisher_headers["FIN-001"])

    assert response.json()[0] == {
        "supplier_id": "SUP-001",
        "name": "Orient Components",
        "hq_country": "Poland",
        "in_my_chain": True,
        "flag": None,
    }


@pytest.mark.parametrize("params", [{}, {"all": "true"}])
def test_suppliers_require_a_token(client, params):
    response = client.get("/suppliers", params=params)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


# PUT /suppliers/{id}/flag: the first write endpoint (specs/2026-12-07-flag-supplier).


def put_flag(client, headers, supplier_id: str, **body):
    return client.put(f"/suppliers/{supplier_id}/flag", headers=headers, json=body)


def flags(client, headers) -> dict[str, dict | None]:
    response = client.get("/suppliers", headers=headers, params={"all": "true"})
    return {s["supplier_id"]: s["flag"] for s in response.json()}


def toy_flags(client, headers, seeded_engine, toy_code: str, finisher_id: str):
    """supplier_id -> flag, from every source line of the toy's detail."""
    with Session(seeded_engine) as session:
        own = session.scalar(
            select(Toy.id).where(
                Toy.toy_code == toy_code, Toy.finisher_id == finisher_id
            )
        )
    body = client.get(f"/toys/{own}", headers=headers).json()
    return {
        source["supplier"]["supplier_id"]: source["supplier"]["flag"]
        for part in body["parts"]
        for source in part["sources"]
    }


def flag_count(seeded_engine) -> int:
    with Session(seeded_engine) as session:
        return session.scalar(select(func.count()).select_from(SupplierFlag))


def test_flag_is_returned_and_shown_in_both_reads(
    client, finisher_headers, seeded_engine
):
    headers = finisher_headers["FIN-001"]
    before = datetime.now(UTC)

    response = put_flag(client, headers, "SUP-001", note="Audit found minors")

    assert response.status_code == 200
    flag = response.json()
    assert flag["flagged_by"] == "fin-001@tract.local"
    assert flag["note"] == "Audit found minors"
    assert datetime.fromisoformat(flag["flagged_at"]) >= before  # UTC, with offset.

    assert flags(client, headers)["SUP-001"] == flag
    assert flags(client, headers)["SUP-002"] is None
    detail = toy_flags(client, headers, seeded_engine, "TOY-0001", "FIN-001")
    assert detail == {"SUP-001": flag, "SUP-002": None}


def test_note_is_optional(client, finisher_headers):
    response = put_flag(client, finisher_headers["FIN-001"], "SUP-002")

    assert response.status_code == 200
    assert response.json()["note"] is None


def test_blank_note_is_stored_as_none(client, finisher_headers):
    response = put_flag(client, finisher_headers["FIN-001"], "SUP-002", note="   ")

    assert response.json()["note"] is None


def test_flagging_twice_keeps_the_first_flag(client, finisher_headers, seeded_engine):
    headers = finisher_headers["FIN-001"]
    first = put_flag(client, headers, "SUP-001", note="first").json()

    second = put_flag(client, headers, "SUP-001", note="second")

    assert second.status_code == 200
    assert second.json() == first
    assert flag_count(seeded_engine) == 1


@pytest.mark.parametrize(
    "supplier_id",
    [
        "SUP-004",  # In FIN-002's chain only.
        "SUP-003",  # In no chain.
        "SUP-999",  # Unknown.
    ],
)
def test_cannot_flag_outside_own_chain(
    client, finisher_headers, seeded_engine, supplier_id
):
    response = put_flag(client, finisher_headers["FIN-001"], supplier_id, note="x")

    assert response.status_code == 404
    assert response.json() == {"detail": "Supplier not found"}
    assert flag_count(seeded_engine) == 0


def test_other_finisher_never_sees_the_flag(client, finisher_headers, seeded_engine):
    put_flag(client, finisher_headers["FIN-001"], "SUP-001", note="FIN-001 only")
    fin2 = finisher_headers["FIN-002"]

    assert flags(client, fin2)["SUP-001"] is None
    detail = toy_flags(client, fin2, seeded_engine, "TOY-0001", "FIN-002")
    assert detail["SUP-001"] is None


def test_each_finisher_flags_a_shared_supplier_independently(client, finisher_headers):
    fin1 = put_flag(client, finisher_headers["FIN-001"], "SUP-001", note="a").json()
    fin2 = put_flag(client, finisher_headers["FIN-002"], "SUP-001", note="b").json()

    assert fin2["flagged_by"] == "fin-002@tract.local"
    assert flags(client, finisher_headers["FIN-001"])["SUP-001"] == fin1
    assert flags(client, finisher_headers["FIN-002"])["SUP-001"] == fin2


def test_flag_requires_a_token(client, seeded_engine):
    response = client.put("/suppliers/SUP-001/flag", json={})

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert flag_count(seeded_engine) == 0


def test_note_over_500_characters_is_rejected(client, finisher_headers, seeded_engine):
    headers = finisher_headers["FIN-001"]

    assert put_flag(client, headers, "SUP-001", note="x" * 501).status_code == 422
    assert flag_count(seeded_engine) == 0
    assert put_flag(client, headers, "SUP-001", note="x" * 500).status_code == 200


def test_cors_preflight_allows_flag_put(client):
    # The browser sends PUT cross-origin only after this preflight succeeds;
    # the frontend tests fake fetch, so only this catches a missing method.
    response = client.options(
        "/suppliers/SUP-001/flag",
        headers={
            "Origin": settings.cors_origin,
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        },
    )

    assert response.status_code == 200
    assert "PUT" in response.headers["access-control-allow-methods"]
    assert response.headers["access-control-allow-origin"] == settings.cors_origin


# DELETE /suppliers/{id}/flag (specs/2026-12-07-unflag-recall).


def delete_flag(client, headers, supplier_id: str):
    return client.delete(f"/suppliers/{supplier_id}/flag", headers=headers)


def status_toy_ids(seeded_engine, finisher_id: str) -> list[int]:
    with Session(seeded_engine) as session:
        return list(
            session.scalars(
                select(ToyStatus.toy_id).where(ToyStatus.finisher_id == finisher_id)
            )
        )


def add_status(seeded_engine, toy_code: str, finisher_id: str) -> int:
    """A status row as PUT /affected-toys/{id}/status will write it."""
    with Session(seeded_engine) as session:
        toy = session.scalar(
            select(Toy.id).where(
                Toy.toy_code == toy_code, Toy.finisher_id == finisher_id
            )
        )
        session.add(
            ToyStatus(
                toy_id=toy,
                finisher_id=finisher_id,
                status=RecallStatus.RECALLED,
                updated_at=datetime.now(UTC),
                updated_by=f"{finisher_id.lower()}@tract.local",
            )
        )
        session.commit()
        return toy


def test_unflag_removes_the_flag_from_every_read(client, finisher_headers):
    headers = finisher_headers["FIN-001"]
    put_flag(client, headers, "SUP-001")

    response = delete_flag(client, headers, "SUP-001")

    assert response.status_code == 204
    assert response.content == b""
    assert flags(client, headers)["SUP-001"] is None
    assert client.get("/affected-toys", headers=headers).json() == []


def test_unflag_removes_status_only_of_toys_no_longer_affected(
    client, finisher_headers, seeded_engine
):
    headers = finisher_headers["FIN-001"]
    put_flag(client, headers, "SUP-001")
    put_flag(client, headers, "SUP-002")
    toy = add_status(seeded_engine, "TOY-0001", "FIN-001")

    delete_flag(client, headers, "SUP-002")
    assert status_toy_ids(seeded_engine, "FIN-001") == [toy]

    delete_flag(client, headers, "SUP-001")
    assert status_toy_ids(seeded_engine, "FIN-001") == []


@pytest.mark.parametrize(
    "supplier_id",
    [
        "SUP-004",  # Flagged by FIN-002 only.
        "SUP-002",  # In FIN-001's chain, not flagged.
        "SUP-999",  # Unknown.
    ],
)
def test_cannot_unflag_without_own_flag(
    client, finisher_headers, seeded_engine, supplier_id
):
    put_flag(client, finisher_headers["FIN-002"], "SUP-004")
    toy = add_status(seeded_engine, "TOY-0002", "FIN-002")

    response = delete_flag(client, finisher_headers["FIN-001"], supplier_id)

    assert response.status_code == 404
    assert response.json() == {"detail": "Flag not found"}
    assert flags(client, finisher_headers["FIN-002"])["SUP-004"] is not None
    assert status_toy_ids(seeded_engine, "FIN-002") == [toy]


def test_unflag_requires_a_token(client, finisher_headers):
    put_flag(client, finisher_headers["FIN-001"], "SUP-001")

    response = client.delete("/suppliers/SUP-001/flag")

    assert response.status_code == 401
    assert flags(client, finisher_headers["FIN-001"])["SUP-001"] is not None


def test_cors_preflight_allows_unflag_delete(client):
    response = client.options(
        "/suppliers/SUP-001/flag",
        headers={
            "Origin": settings.cors_origin,
            "Access-Control-Request-Method": "DELETE",
            "Access-Control-Request-Headers": "Authorization",
        },
    )

    assert response.status_code == 200
    assert "DELETE" in response.headers["access-control-allow-methods"]
