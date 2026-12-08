from datetime import UTC, datetime

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import Base, make_engine
from app.models import (
    BomLine,
    Factory,
    Finisher,
    Part,
    PartSource,
    RecallStatus,
    Supplier,
    SupplierFlag,
    Toy,
    ToyStatus,
    User,
)


@pytest.fixture
def engine(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    return engine


def add_finisher(session: Session) -> Finisher:
    finisher = Finisher(finisher_id="FIN-001", name="Brightwell", hq_country="UK")
    session.add(finisher)
    return finisher


def make_toy(**overrides) -> Toy:
    fields = dict(
        toy_code="TOY-0001",
        finisher_id="FIN-001",
        name="Comet Fort",
        retail_price_cents=1227,
        units_per_year=1000,
    )
    return Toy(**(fields | overrides))


def test_create_all_creates_all_tables(engine):
    assert set(inspect(engine).get_table_names()) == {
        "finisher",
        "supplier",
        "factory",
        "part",
        "part_source",
        "toy",
        "bom_line",
        "user",
        "supplier_flag",
        "toy_status",
    }


def test_same_toy_code_allowed_for_two_finishers(engine):
    with Session(engine) as session:
        add_finisher(session)
        session.add(Finisher(finisher_id="FIN-004", name="Kestrel", hq_country="UK"))
        session.add_all([make_toy(), make_toy(finisher_id="FIN-004")])
        session.commit()


def test_duplicate_toy_code_for_one_finisher_rejected(engine):
    with Session(engine) as session:
        add_finisher(session)
        session.add_all([make_toy(), make_toy(name="Other")])
        with pytest.raises(IntegrityError):
            session.commit()


@pytest.mark.parametrize("price", [0, -100])
def test_non_positive_price_rejected(engine, price):
    with Session(engine) as session:
        add_finisher(session)
        session.add(make_toy(retail_price_cents=price))
        with pytest.raises(IntegrityError):
            session.commit()


def test_toy_without_known_finisher_rejected(engine):
    with Session(engine) as session:
        session.add(make_toy(finisher_id="FIN-999"))
        with pytest.raises(IntegrityError):
            session.commit()


def test_relationships_walk_from_toy_to_supplier(engine):
    with Session(engine) as session:
        add_finisher(session)
        session.add_all(
            [
                Supplier(supplier_id="SUP-001", name="Orient", hq_country="Poland"),
                Factory(
                    factory_id="FAC-0001",
                    supplier_id="SUP-001",
                    name="Orient — Rayong Plant",
                    address_line=None,
                    city=None,
                    country="Thailand",
                ),
                Part(part_id="PRT-0001", name="wheel"),
                PartSource(
                    part_id="PRT-0001", factory_id="FAC-0001", unit_cost_cents=440
                ),
                make_toy(),
            ]
        )
        session.flush()
        toy = session.query(Toy).one()
        session.add(BomLine(toy_id=toy.id, part_id="PRT-0001", quantity=4))
        session.commit()

        line = toy.bom_lines[0]
        assert line.quantity == 4
        assert line.part.sources[0].factory.supplier.supplier_id == "SUP-001"
        assert toy.finisher.finisher_id == "FIN-001"


def make_user(**overrides) -> User:
    fields = dict(email="fin-001@tract.local", finisher_id="FIN-001", password_hash="x")
    return User(**(fields | overrides))


def test_duplicate_user_email_rejected(engine):
    with Session(engine) as session:
        add_finisher(session)
        session.add_all([make_user(), make_user()])
        with pytest.raises(IntegrityError):
            session.commit()


def test_user_without_known_finisher_rejected(engine):
    with Session(engine) as session:
        session.add(make_user(finisher_id="FIN-999"))
        with pytest.raises(IntegrityError):
            session.commit()


def make_flag(**overrides) -> SupplierFlag:
    fields = dict(
        finisher_id="FIN-001",
        supplier_id="SUP-001",
        flagged_at=datetime.now(UTC),
        flagged_by="fin-001@tract.local",
        note=None,
    )
    return SupplierFlag(**(fields | overrides))


def add_finisher_and_supplier(session: Session) -> None:
    add_finisher(session)
    session.add(Supplier(supplier_id="SUP-001", name="Orient", hq_country="Poland"))


def test_flag_with_note_stored(engine):
    with Session(engine) as session:
        add_finisher_and_supplier(session)
        session.add(make_flag(note="x" * 500))
        session.commit()


def test_duplicate_flag_for_one_finisher_rejected(engine):
    with Session(engine) as session:
        add_finisher_and_supplier(session)
        session.add_all([make_flag(), make_flag(note="again")])
        with pytest.raises(IntegrityError):
            session.commit()


def test_note_over_500_characters_rejected(engine):
    with Session(engine) as session:
        add_finisher_and_supplier(session)
        session.add(make_flag(note="x" * 501))
        with pytest.raises(IntegrityError):
            session.commit()


def make_status(toy_id: int, status: str) -> ToyStatus:
    return ToyStatus(
        toy_id=toy_id,
        finisher_id="FIN-001",
        status=status,
        updated_at=datetime.now(UTC),
        updated_by="fin-001@tract.local",
    )


@pytest.mark.parametrize("status", list(RecallStatus))
def test_known_toy_status_stored(engine, status):
    with Session(engine) as session:
        add_finisher(session)
        toy = make_toy()
        session.add(toy)
        session.flush()
        session.add(make_status(toy.id, status))
        session.commit()


def test_unknown_toy_status_rejected(engine):
    with Session(engine) as session:
        add_finisher(session)
        toy = make_toy()
        session.add(toy)
        session.flush()
        session.add(make_status(toy.id, "shipped"))
        with pytest.raises(IntegrityError):
            session.commit()
