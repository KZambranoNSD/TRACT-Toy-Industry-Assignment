import pytest
from sqlalchemy import func, select

from app.models import BomLine, Toy
from app.seed import (
    SeedError,
    load_bom,
    load_factories,
    load_finishers,
    load_parts,
    load_suppliers,
    load_toys,
)


def load_all(session, data_dir):
    finisher_ids = load_finishers(session, data_dir)
    supplier_ids = load_suppliers(session, data_dir)
    supplier_of = load_factories(session, data_dir, supplier_ids)
    part_ids = load_parts(session, data_dir, supplier_of)
    toys_by_code = load_toys(session, data_dir, finisher_ids)
    load_bom(session, data_dir, toys_by_code, part_ids)
    session.flush()


def parts_list(toy: Toy) -> list[tuple[str, int]]:
    return sorted((line.part_id, line.quantity) for line in toy.bom_lines)


def test_counts(session, valid_dir):
    load_all(session, valid_dir)
    assert session.scalar(select(func.count()).select_from(Toy)) == 3
    assert session.scalar(select(func.count()).select_from(BomLine)) == 7


def test_toy_under_two_finishers_has_two_records(session, valid_dir):  # Q1
    load_all(session, valid_dir)
    toys = session.scalars(
        select(Toy).where(Toy.toy_code == "TOY-0001").order_by(Toy.finisher_id)
    ).all()

    assert [(t.finisher_id, t.retail_price_cents, t.units_per_year) for t in toys] == [
        ("FIN-001", 1227, 1000),
        ("FIN-002", 1236, 2000),
    ]
    # Each record has its own full copy of the shared parts list.
    assert parts_list(toys[0]) == [("PRT-0001", 4), ("PRT-0002", 2)]
    assert parts_list(toys[1]) == [("PRT-0001", 4), ("PRT-0002", 2)]
    assert {line.toy_id for line in toys[0].bom_lines} == {toys[0].id}


def test_price_stored_as_cents(session, valid_dir):  # Q8
    load_all(session, valid_dir)
    toy = session.scalars(select(Toy).where(Toy.toy_code == "TOY-0002")).one()
    assert toy.retail_price_cents == 3950


@pytest.mark.parametrize(
    ("file", "old", "new", "rule"),
    [
        ("toys.csv", "FIN-002,39.5", "FIN-999,39.5", "unknown finisher_id FIN-999"),
        (
            "toys.csv",
            "TOY-0001,Comet Fort,FIN-002",
            "TOY-0001,Comet Fort,FIN-001",
            "duplicate toy for finisher",
        ),
        ("toys.csv", ",500", ",0", "units_per_year '0' is not a positive integer"),
        ("toys.csv", ",500", ",5.5", "is not a positive integer"),
        ("toys.csv", "39.5", "0.00", "retail_price_usd must be positive"),
        (
            "bill_of_materials.csv",
            "TOY-0002,PRT-0002",
            "TOY-0009,PRT-0002",
            "unknown toy_id TOY-0009",
        ),
        (
            "bill_of_materials.csv",
            "TOY-0002,PRT-0003",
            "TOY-0002,PRT-0009",
            "unknown part_id PRT-0009",
        ),
        (
            "bill_of_materials.csv",
            "TOY-0002,PRT-0003,12",
            "TOY-0002,PRT-0002,12",
            "duplicate toy and part pair",
        ),
        ("bill_of_materials.csv", ",12", ",0", "quantity '0' is not a positive"),
        ("bill_of_materials.csv", ",12", ",-1", "quantity '-1' is not a positive"),
    ],
)
def test_toy_and_bom_rule_violations(session, broken_copy, file, old, new, rule):
    data_dir = broken_copy(file, old, new)
    with pytest.raises(SeedError, match=rule) as error:
        load_all(session, data_dir)
    assert error.value.file == file
