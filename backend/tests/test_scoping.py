"""Isolation of app/scoping.py, on the valid fixtures seeded for two Finishers.

FIN-001 owns one TOY-0001 record; FIN-002 owns the other TOY-0001 record and
TOY-0002. SUP-004 is in FIN-002's chain only (tests/fixtures/README.md).
"""

import inspect

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Toy
from app.scoping import (
    get_supplier,
    get_toy,
    get_toy_chain,
    list_suppliers,
    list_toys,
)


@pytest.fixture
def db(seeded_engine):
    with Session(seeded_engine) as session:
        yield session


def toy_id(db: Session, toy_code: str, finisher_id: str) -> int:
    return db.scalar(
        select(Toy.id).where(Toy.toy_code == toy_code, Toy.finisher_id == finisher_id)
    )


def test_each_finisher_lists_only_its_own_toys(db):
    fin1 = list_toys(db, "FIN-001")
    fin2 = list_toys(db, "FIN-002")

    assert [(t.toy_code, t.finisher_id) for t in fin1] == [("TOY-0001", "FIN-001")]
    assert [(t.toy_code, t.finisher_id) for t in fin2] == [
        ("TOY-0001", "FIN-002"),
        ("TOY-0002", "FIN-002"),
    ]


def test_unknown_finisher_lists_nothing(db):
    assert list_toys(db, "FIN-999") == []


def test_get_toy_returns_own_record(db):
    own = toy_id(db, "TOY-0001", "FIN-001")

    toy = get_toy(db, "FIN-001", own)
    assert toy is not None
    assert toy.finisher_id == "FIN-001"


@pytest.mark.parametrize("toy_code", ["TOY-0001", "TOY-0002"])
def test_get_toy_hides_the_other_finishers_record(db, toy_code):
    # TOY-0001 is the same code under both Finishers (Q1): still another record.
    other = toy_id(db, toy_code, "FIN-002")

    assert get_toy(db, "FIN-001", other) is None


def test_get_toy_unknown_id_is_none(db):
    assert get_toy(db, "FIN-001", 999_999) is None


def ids(rows) -> list[str]:
    return [row.supplier.supplier_id for row in rows]


def test_default_lists_only_suppliers_in_own_chain(db):
    assert ids(list_suppliers(db, "FIN-001")) == ["SUP-001", "SUP-002"]
    assert ids(list_suppliers(db, "FIN-002")) == ["SUP-001", "SUP-002", "SUP-004"]


def test_default_rows_are_all_in_my_chain(db):
    assert all(row.in_my_chain for row in list_suppliers(db, "FIN-002"))


def test_view_all_lists_every_supplier_marked_for_the_caller(db):
    fin1 = list_suppliers(db, "FIN-001", include_all=True)
    fin2 = list_suppliers(db, "FIN-002", include_all=True)

    assert {r.supplier.supplier_id: r.in_my_chain for r in fin1} == {
        "SUP-001": True,
        "SUP-002": True,
        "SUP-003": False,
        "SUP-004": False,
    }
    assert {r.supplier.supplier_id: r.in_my_chain for r in fin2} == {
        "SUP-001": True,
        "SUP-002": True,
        "SUP-003": False,
        "SUP-004": True,
    }


def test_unknown_finisher_has_empty_chain(db):
    assert list_suppliers(db, "FIN-999") == []
    rows = list_suppliers(db, "FIN-999", include_all=True)
    assert len(rows) == 4
    assert not any(row.in_my_chain for row in rows)


def test_get_supplier_finds_own_chain_supplier(db):
    supplier = get_supplier(db, "FIN-002", "SUP-004")
    assert supplier is not None
    assert supplier.supplier_id == "SUP-004"


@pytest.mark.parametrize("supplier_id", ["SUP-004", "SUP-003", "SUP-999"])
def test_get_supplier_hides_suppliers_outside_own_chain(db, supplier_id):
    # SUP-004 is listed by "view all" for FIN-001, but FIN-001 cannot act on it.
    assert get_supplier(db, "FIN-001", supplier_id) is None


def test_every_scoping_function_requires_finisher_id():
    for function in (
        list_toys,
        get_toy,
        get_toy_chain,
        list_suppliers,
        get_supplier,
    ):
        parameter = inspect.signature(function).parameters["finisher_id"]
        assert parameter.default is inspect.Parameter.empty, function.__name__
