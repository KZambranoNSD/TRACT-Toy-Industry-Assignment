"""Isolation of app/scoping.py, on the valid fixtures seeded for two Finishers.

FIN-001 owns one TOY-0001 record; FIN-002 owns the other TOY-0001 record and
TOY-0002. SUP-004 is in FIN-002's chain only (tests/fixtures/README.md).
"""

import inspect
from datetime import UTC, datetime

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session

from app.models import RecallStatus, SupplierFlag, Toy, ToyStatus
from app.scoping import (
    flag_supplier,
    flags_by_supplier,
    get_supplier,
    get_toy,
    get_toy_chain,
    list_affected_toys,
    list_suppliers,
    list_toys,
    set_toy_status,
    summarize_exposure,
    unflag_supplier,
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


def flag(db: Session, finisher_id: str, supplier_id: str, note: str | None = None):
    email = f"{finisher_id.lower()}@tract.local"
    return flag_supplier(db, finisher_id, supplier_id, email, note)


def flag_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(SupplierFlag))


def test_flag_supplier_stores_who_when_and_note(db):
    before = datetime.now(UTC).replace(tzinfo=None)
    created = flag(db, "FIN-001", "SUP-001", "Audit found minors")

    db.expire_all()  # Read back from the database, not the session.
    stored = flags_by_supplier(db, "FIN-001")["SUP-001"]
    assert stored.id == created.id
    assert stored.flagged_by == "fin-001@tract.local"
    assert stored.note == "Audit found minors"
    assert stored.flagged_at >= before  # Stored as naive UTC.


def test_flag_supplier_twice_returns_first_flag_unchanged(db):
    first = flag(db, "FIN-001", "SUP-001", "first")
    second = flag(db, "FIN-001", "SUP-001", "second")

    assert second.id == first.id
    assert second.note == "first"
    assert flag_count(db) == 1


@pytest.mark.parametrize("supplier_id", ["SUP-004", "SUP-003", "SUP-999"])
def test_flag_supplier_outside_own_chain_is_none_and_writes_nothing(db, supplier_id):
    assert flag(db, "FIN-001", supplier_id) is None
    assert flag_count(db) == 0


def test_flags_are_per_finisher(db):
    fin1 = flag(db, "FIN-001", "SUP-001", "FIN-001's reason")

    assert flags_by_supplier(db, "FIN-002") == {}
    fin2_row = list_suppliers(db, "FIN-002")[0]
    assert fin2_row.supplier.supplier_id == "SUP-001"
    assert fin2_row.flag is None

    fin2 = flag(db, "FIN-002", "SUP-001")
    assert fin2.id != fin1.id
    assert fin2.note is None
    assert flags_by_supplier(db, "FIN-001")["SUP-001"].note == "FIN-001's reason"


def test_list_suppliers_rows_carry_the_callers_flag(db):
    flag(db, "FIN-002", "SUP-004")

    rows = {r.supplier.supplier_id: r.flag for r in list_suppliers(db, "FIN-002")}
    assert rows["SUP-004"] is not None
    assert rows["SUP-001"] is None
    # View all keeps unflagged suppliers outside the chain.
    assert len(list_suppliers(db, "FIN-002", include_all=True)) == 4


def trace(db: Session, finisher_id: str) -> dict[str, list[tuple]]:
    """toy_code -> [(part_id, quantity, factory_id, supplier_id, alternatives)]."""
    return {
        affected.toy.toy_code: [
            (
                path.part.part_id,
                path.quantity,
                path.factory.factory_id,
                path.supplier.supplier_id,
                [s.supplier_id for s in path.alternatives],
            )
            for path in affected.paths
        ]
        for affected in list_affected_toys(db, finisher_id)
    }


def test_no_flags_means_no_affected_toys(db):
    assert list_affected_toys(db, "FIN-001") == []
    assert list_affected_toys(db, "FIN-002") == []


def test_affected_toy_lists_every_path_to_the_flagged_supplier(db):
    flag(db, "FIN-001", "SUP-001")

    # PRT-0002 is dual-sourced (Q2): the unflagged SUP-002 is its alternative.
    assert trace(db, "FIN-001") == {
        "TOY-0001": [
            ("PRT-0001", 4, "FAC-0001", "SUP-001", []),
            ("PRT-0002", 2, "FAC-0002", "SUP-001", ["SUP-002"]),
        ]
    }


def test_affected_toy_is_the_callers_own_record(db):
    flag(db, "FIN-001", "SUP-001")

    [affected] = list_affected_toys(db, "FIN-001")
    assert affected.toy.finisher_id == "FIN-001"
    assert affected.paths[0].flag.finisher_id == "FIN-001"


def test_flagged_alternative_becomes_a_path(db):
    flag(db, "FIN-001", "SUP-002")

    assert trace(db, "FIN-001") == {
        "TOY-0001": [("PRT-0002", 2, "FAC-0003", "SUP-002", ["SUP-001"])]
    }

    flag(db, "FIN-001", "SUP-001")

    assert trace(db, "FIN-001") == {
        "TOY-0001": [
            ("PRT-0001", 4, "FAC-0001", "SUP-001", []),
            ("PRT-0002", 2, "FAC-0002", "SUP-001", []),
            ("PRT-0002", 2, "FAC-0003", "SUP-002", []),
        ]
    }


def test_supplier_used_by_one_toy_affects_only_that_toy(db):
    flag(db, "FIN-002", "SUP-004")

    assert trace(db, "FIN-002") == {
        "TOY-0002": [("PRT-0004", 3, "FAC-0005", "SUP-004", [])]
    }


def test_another_finishers_flag_never_affects_your_toys(db):
    # FIN-002 owns its own TOY-0001 record using SUP-001 (Q1).
    flag(db, "FIN-001", "SUP-001")
    assert list_affected_toys(db, "FIN-002") == []

    flag(db, "FIN-002", "SUP-004")
    assert set(trace(db, "FIN-001")) == {"TOY-0001"}
    assert set(trace(db, "FIN-002")) == {"TOY-0002"}


def test_affected_toys_take_one_query(db):
    flag(db, "FIN-001", "SUP-001")
    flag(db, "FIN-001", "SUP-002")
    toy = toy_id(db, "TOY-0001", "FIN-001")
    set_toy_status(db, "FIN-001", toy, RecallStatus.RECALLED, "fin-001@tract.local")
    db.expire_all()
    statements: list[str] = []

    def count(_conn, _cursor, statement: str, *_args) -> None:
        # db.py issues BEGIN itself on SQLite; it is not a query.
        if statement != "BEGIN":
            statements.append(statement)

    event.listen(db.get_bind(), "before_cursor_execute", count)
    try:
        affected = list_affected_toys(db, "FIN-001")
        # Reading the paths must not lazy-load anything either.
        trace_rows = [(p.part.name, p.supplier.name) for p in affected[0].paths]
        status = affected[0].status.status  # Loaded in the same statement.
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", count)

    assert len(trace_rows) == 3
    assert status == RecallStatus.RECALLED
    assert len(statements) == 1


def test_every_scoping_function_requires_finisher_id():
    for function in (
        list_toys,
        get_toy,
        get_toy_chain,
        list_suppliers,
        get_supplier,
        flag_supplier,
        flags_by_supplier,
        list_affected_toys,
        unflag_supplier,
        set_toy_status,
        summarize_exposure,
    ):
        parameter = inspect.signature(function).parameters["finisher_id"]
        assert parameter.default is inspect.Parameter.empty, function.__name__


# Unflag (specs/2026-12-07-unflag-recall).


def add_status(db: Session, finisher_id: str, toy_code: str) -> None:
    """A status row as group 2's set_toy_status will write it."""
    db.add(
        ToyStatus(
            toy_id=toy_id(db, toy_code, finisher_id),
            finisher_id=finisher_id,
            status=RecallStatus.RECALL_IN_PROGRESS,
            updated_at=datetime.now(UTC),
            updated_by=f"{finisher_id.lower()}@tract.local",
        )
    )
    db.commit()


def statuses(db: Session, finisher_id: str) -> list[int]:
    return list(
        db.scalars(select(ToyStatus.toy_id).where(ToyStatus.finisher_id == finisher_id))
    )


def test_unflag_removes_the_flag(db):
    flag(db, "FIN-001", "SUP-001")

    assert unflag_supplier(db, "FIN-001", "SUP-001") is True

    assert flags_by_supplier(db, "FIN-001") == {}
    assert list_affected_toys(db, "FIN-001") == []


def test_unflag_keeps_status_while_another_flag_affects_the_toy(db):
    # TOY-0001 reaches SUP-001 and SUP-002 (dual-sourced PRT-0002).
    flag(db, "FIN-001", "SUP-001")
    flag(db, "FIN-001", "SUP-002")
    add_status(db, "FIN-001", "TOY-0001")
    toy = toy_id(db, "TOY-0001", "FIN-001")

    unflag_supplier(db, "FIN-001", "SUP-002")
    assert statuses(db, "FIN-001") == [toy]

    unflag_supplier(db, "FIN-001", "SUP-001")
    assert statuses(db, "FIN-001") == []


def test_reflag_starts_without_the_old_status(db):
    flag(db, "FIN-001", "SUP-001")
    add_status(db, "FIN-001", "TOY-0001")
    unflag_supplier(db, "FIN-001", "SUP-001")

    flag(db, "FIN-001", "SUP-001")

    assert statuses(db, "FIN-001") == []


@pytest.mark.parametrize(
    "supplier_id",
    [
        "SUP-004",  # Flagged by FIN-002 only.
        "SUP-002",  # In FIN-001's chain, not flagged.
        "SUP-999",  # Unknown.
    ],
)
def test_unflag_without_own_flag_is_false_and_changes_nothing(db, supplier_id):
    flag(db, "FIN-001", "SUP-001")
    flag(db, "FIN-002", "SUP-004")
    add_status(db, "FIN-002", "TOY-0002")

    assert unflag_supplier(db, "FIN-001", supplier_id) is False

    assert set(flags_by_supplier(db, "FIN-001")) == {"SUP-001"}
    assert set(flags_by_supplier(db, "FIN-002")) == {"SUP-004"}
    assert statuses(db, "FIN-002") == [toy_id(db, "TOY-0002", "FIN-002")]


def test_unflag_never_touches_another_finishers_statuses(db):
    # Both Finishers flag SUP-001 and track their own TOY-0001 record.
    flag(db, "FIN-001", "SUP-001")
    flag(db, "FIN-002", "SUP-001")
    add_status(db, "FIN-001", "TOY-0001")
    add_status(db, "FIN-002", "TOY-0001")

    unflag_supplier(db, "FIN-001", "SUP-001")

    assert statuses(db, "FIN-001") == []
    assert statuses(db, "FIN-002") == [toy_id(db, "TOY-0001", "FIN-002")]
    assert set(flags_by_supplier(db, "FIN-002")) == {"SUP-001"}


# Exposure summary (specs/2026-12-08-exposure-summary).


def counts(db: Session, finisher_id: str) -> tuple:
    """(affected toys, parts, suppliers, (halted, in progress, recalled))."""
    s = summarize_exposure(db, finisher_id)
    return (
        s.affected_toys,
        s.affected_parts,
        s.flagged_suppliers,
        tuple(s.by_status[status] for status in RecallStatus),
    )


def test_summary_totals_are_the_finishers_own(db):
    fin1 = summarize_exposure(db, "FIN-001")
    fin2 = summarize_exposure(db, "FIN-002")

    assert (fin1.total_toys, fin1.total_parts, fin1.total_suppliers) == (1, 2, 2)
    assert (fin2.total_toys, fin2.total_parts, fin2.total_suppliers) == (2, 4, 3)


def test_nothing_flagged_counts_zero(db):
    assert counts(db, "FIN-001") == (0, 0, 0, (0, 0, 0))


def test_summary_counts_one_flag(db):
    flag(db, "FIN-001", "SUP-001")

    assert counts(db, "FIN-001") == (1, 2, 1, (1, 0, 0))


def test_a_part_in_two_affected_toys_counts_once(db):
    # FIN-002's TOY-0001 and TOY-0002 both use PRT-0002.
    flag(db, "FIN-002", "SUP-001")

    assert counts(db, "FIN-002") == (2, 3, 1, (2, 0, 0))


def test_a_dual_sourced_part_counts_once_with_both_suppliers(db):
    flag(db, "FIN-001", "SUP-001")
    flag(db, "FIN-001", "SUP-002")

    assert counts(db, "FIN-001") == (1, 2, 2, (1, 0, 0))


def test_status_counts_follow_status_changes_and_unflag(db):
    flag(db, "FIN-002", "SUP-001")
    toy = toy_id(db, "TOY-0002", "FIN-002")

    set_toy_status(db, "FIN-002", toy, RecallStatus.RECALLED, "fin-002@tract.local")
    assert counts(db, "FIN-002")[3] == (1, 0, 1)

    unflag_supplier(db, "FIN-002", "SUP-001")
    assert counts(db, "FIN-002") == (0, 0, 0, (0, 0, 0))


def test_summary_never_counts_another_finishers_flags_or_statuses(db):
    flag(db, "FIN-001", "SUP-001")
    toy = toy_id(db, "TOY-0001", "FIN-001")
    set_toy_status(db, "FIN-001", toy, RecallStatus.RECALLED, "fin-001@tract.local")

    assert counts(db, "FIN-002") == (0, 0, 0, (0, 0, 0))
