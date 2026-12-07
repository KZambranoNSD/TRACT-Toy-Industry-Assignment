import pytest
from sqlalchemy import select

from app.models import Factory, Finisher, Supplier
from app.seed import SeedError, load_factories, load_finishers, load_suppliers


def load_reference(session, data_dir):
    load_finishers(session, data_dir)
    supplier_ids = load_suppliers(session, data_dir)
    load_factories(session, data_dir, supplier_ids)
    session.flush()


def test_loads_reference_rows(session, valid_dir):
    load_reference(session, valid_dir)

    assert session.scalars(select(Finisher.finisher_id)).all() == [
        "FIN-001",
        "FIN-002",
    ]
    assert len(session.scalars(select(Supplier)).all()) == 3
    assert len(session.scalars(select(Factory)).all()) == 4


def test_factory_name_keeps_utf8_em_dash(session, valid_dir):
    load_reference(session, valid_dir)
    assert session.get(Factory, "FAC-0001").name == "Orient Components — Rayong Plant"


def test_empty_address_and_city_become_null(session, valid_dir):  # Q3
    load_reference(session, valid_dir)
    factory = session.get(Factory, "FAC-0003")
    assert factory.address_line is None
    assert factory.city is None
    assert factory.country == "India"


def test_supplier_without_factories_is_kept(session, valid_dir):  # Q4
    load_reference(session, valid_dir)
    assert session.get(Supplier, "SUP-003").factories == []


def test_shared_factory_name_kept_as_two_factories(session, valid_dir):  # Q6
    load_reference(session, valid_dir)
    names = session.scalars(
        select(Factory.factory_id).where(
            Factory.name == "Orient Components — Rayong Plant"
        )
    ).all()
    assert sorted(names) == ["FAC-0001", "FAC-0002"]


@pytest.mark.parametrize(
    ("file", "old", "new", "rule"),
    [
        (
            "factories.csv",
            "FAC-0004,SUP-002",
            "FAC-0004,SUP-999",
            "unknown supplier_id",
        ),
        ("factories.csv", "FAC-0004,", "FAC-0001,", "duplicate factory_id"),
        ("suppliers.csv", "SUP-003,", "SUP-002,", "duplicate supplier_id"),
        ("finishers.csv", "Kestrel Play", "", "finisher_name is empty"),
        ("finishers.csv", "hq_country", "country", "expected header"),
    ],
)
def test_reference_rule_violations(session, broken_copy, file, old, new, rule):
    data_dir = broken_copy(file, old, new)
    with pytest.raises(SeedError, match=rule) as error:
        load_reference(session, data_dir)
    assert error.value.file == file


def test_error_names_the_line(session, broken_copy):
    data_dir = broken_copy("factories.csv", "FAC-0004,SUP-002", "FAC-0004,SUP-999")
    with pytest.raises(SeedError) as error:
        load_reference(session, data_dir)
    assert error.value.line == 5
    assert str(error.value).startswith("factories.csv, line 5:")


def test_missing_file(session, tmp_path):
    with pytest.raises(SeedError, match="file not found"):
        load_finishers(session, tmp_path)
