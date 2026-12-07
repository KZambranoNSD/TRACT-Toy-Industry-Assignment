"""Isolation of app/scoping.py, on the valid fixtures seeded for two Finishers.

FIN-001 owns one TOY-0001 record; FIN-002 owns the other TOY-0001 record and
TOY-0002. SUP-004 is in FIN-002's chain only (tests/fixtures/README.md).
"""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Toy
from app.scoping import get_toy, list_toys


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
