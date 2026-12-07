import pytest
from sqlalchemy import func, select

from app.models import Part, PartSource
from app.seed import (
    SeedError,
    load_factories,
    load_finishers,
    load_parts,
    load_suppliers,
)


def load_through_parts(session, data_dir):
    load_finishers(session, data_dir)
    supplier_ids = load_suppliers(session, data_dir)
    supplier_of = load_factories(session, data_dir, supplier_ids)
    part_ids = load_parts(session, data_dir, supplier_of)
    session.flush()
    return part_ids


def test_counts(session, valid_dir):
    assert load_through_parts(session, valid_dir) == {
        "PRT-0001",
        "PRT-0002",
        "PRT-0003",
        "PRT-0004",  # Isolation: only in FIN-002's TOY-0002.
    }
    assert session.scalar(select(func.count()).select_from(Part)) == 4
    assert session.scalar(select(func.count()).select_from(PartSource)) == 5


def test_dual_sourced_part_has_one_part_and_two_sources(session, valid_dir):  # Q2
    load_through_parts(session, valid_dir)
    part = session.get(Part, "PRT-0002")
    sources = sorted(
        (s.factory_id, s.factory.supplier_id, s.unit_cost_cents) for s in part.sources
    )
    assert sources == [("FAC-0002", "SUP-001", 215), ("FAC-0003", "SUP-002", 205)]


def test_same_name_supplier_factory_kept_as_two_parts(session, valid_dir):  # Q7
    load_through_parts(session, valid_dir)
    assert session.get(Part, "PRT-0001").name == "wheel"
    assert session.get(Part, "PRT-0003").name == "wheel"


@pytest.mark.parametrize(("value", "expected"), [("4.4", 440), ("3.10", 310)])
def test_cost_stored_as_cents(session, valid_dir, value, expected):  # Q8
    load_through_parts(session, valid_dir)
    part_id = "PRT-0001" if value == "4.4" else "PRT-0003"
    source = session.scalars(
        select(PartSource).where(PartSource.part_id == part_id)
    ).one()
    assert source.unit_cost_cents == expected


@pytest.mark.parametrize(
    ("old", "new", "rule"),
    [
        (
            "PRT-0001,wheel,SUP-001",
            "PRT-0001,wheel,SUP-002",
            "differs from factory FAC-0001's supplier SUP-001",
        ),
        ("SUP-002,FAC-0003", "SUP-002,FAC-9999", "unknown factory_id FAC-9999"),
        (
            "PRT-0002,LED array,SUP-002",
            "PRT-0002,LED panel,SUP-002",
            "part PRT-0002 named 'LED panel'",
        ),
        (
            "PRT-0003,wheel,SUP-001,FAC-0001,3.10",
            "PRT-0001,wheel,SUP-001,FAC-0001,3.10",
            "duplicate part source",
        ),
        ("4.4", "0", "must be positive"),
        ("4.4", "-4.4", "not money"),
        ("4.4", "4.405", "not money"),
        ("4.4", "four", "not money"),
        ("4.4", "", "unit_cost_usd is empty"),
    ],
)
def test_part_rule_violations(session, broken_copy, old, new, rule):
    data_dir = broken_copy("parts.csv", old, new)
    with pytest.raises(SeedError, match=rule) as error:
        load_through_parts(session, data_dir)
    assert error.value.file == "parts.csv"
