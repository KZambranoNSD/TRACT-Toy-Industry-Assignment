"""get_toy_chain on the fixtures (tests/fixtures/README.md).

FIN-001's TOY-0001: PRT-0001 x4 (FAC-0001, SUP-001) and PRT-0002 x2, which is
dual-sourced (FAC-0002 of SUP-001, FAC-0003 of SUP-002). FIN-002's TOY-0002
also uses PRT-0004 from the FIN-002-only supplier SUP-004.
"""

import pytest
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.models import Toy
from app.scoping import get_toy_chain


@pytest.fixture
def db(seeded_engine):
    with Session(seeded_engine) as session:
        yield session


def toy_id(db: Session, toy_code: str, finisher_id: str) -> int:
    return db.scalar(
        select(Toy.id).where(Toy.toy_code == toy_code, Toy.finisher_id == finisher_id)
    )


def chain(toy: Toy) -> dict[str, tuple[int, list[tuple[str, str]]]]:
    """part_id -> (quantity, [(factory_id, supplier_id), ...])."""
    return {
        line.part.part_id: (
            line.quantity,
            sorted(
                (source.factory.factory_id, source.factory.supplier.supplier_id)
                for source in line.part.sources
            ),
        )
        for line in toy.bom_lines
    }


def test_returns_the_full_chain_with_quantities(db):
    toy = get_toy_chain(db, "FIN-001", toy_id(db, "TOY-0001", "FIN-001"))

    assert toy is not None
    assert chain(toy) == {
        "PRT-0001": (4, [("FAC-0001", "SUP-001")]),
        "PRT-0002": (2, [("FAC-0002", "SUP-001"), ("FAC-0003", "SUP-002")]),
    }


def test_reaches_a_supplier_only_that_finisher_uses(db):
    toy = get_toy_chain(db, "FIN-002", toy_id(db, "TOY-0002", "FIN-002"))

    assert chain(toy)["PRT-0004"] == (3, [("FAC-0005", "SUP-004")])


@pytest.mark.parametrize("toy_code", ["TOY-0001", "TOY-0002"])
def test_hides_the_other_finishers_toy(db, toy_code):
    # TOY-0001 is the same code under both Finishers (Q1): still another record.
    assert get_toy_chain(db, "FIN-001", toy_id(db, toy_code, "FIN-002")) is None


def test_unknown_id_is_none(db):
    assert get_toy_chain(db, "FIN-001", 999_999) is None


def test_walking_the_loaded_chain_runs_no_more_queries(db, seeded_engine):
    toy = get_toy_chain(db, "FIN-002", toy_id(db, "TOY-0002", "FIN-002"))
    statements: list[str] = []
    event.listen(
        seeded_engine,
        "before_cursor_execute",
        lambda _conn, _cursor, statement, *_: statements.append(statement),
    )

    chain(toy)

    assert statements == []
