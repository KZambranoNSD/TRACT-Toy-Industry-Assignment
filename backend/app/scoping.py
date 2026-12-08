"""Every query that touches Finisher data, each scoped by a required finisher_id.

Routes get the finisher_id only from the CurrentFinisherId dependency and read
Finisher data only through these functions (specs/2026-12-07-isolation).
A record outside the caller's scope is returned as None, never as an error
that would reveal it exists; routes turn None into a 404.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import groupby

from sqlalchemy import ColumnElement, Select, delete, distinct, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import (
    BomLine,
    Factory,
    Part,
    PartSource,
    RecallStatus,
    Supplier,
    SupplierFlag,
    Toy,
    ToyStatus,
)


def list_toys(session: Session, finisher_id: str) -> Sequence[Toy]:
    """The Finisher's own toy records, by toy code."""
    return session.scalars(
        select(Toy).where(Toy.finisher_id == finisher_id).order_by(Toy.toy_code)
    ).all()


def get_toy(session: Session, finisher_id: str, toy_id: int) -> Toy | None:
    """One of the Finisher's toy records, or None if missing or not theirs."""
    return session.scalar(
        select(Toy).where(Toy.id == toy_id, Toy.finisher_id == finisher_id)
    )


def get_toy_chain(session: Session, finisher_id: str, toy_id: int) -> Toy | None:
    """One of the Finisher's toys with its full chain loaded, or None.

    toy -> bom_lines (quantity) -> part -> sources -> factory -> supplier.
    The scope is checked on the toy; everything else is reached from it.
    selectinload keeps this to one query per level, however many parts.
    """
    return session.scalar(
        select(Toy)
        .where(Toy.id == toy_id, Toy.finisher_id == finisher_id)
        .options(
            selectinload(Toy.bom_lines)
            .selectinload(BomLine.part)
            .selectinload(Part.sources)
            .selectinload(PartSource.factory)
            .selectinload(Factory.supplier)
        )
    )


@dataclass(frozen=True)
class SupplierRow:
    supplier: Supplier
    in_my_chain: bool  # Only ever about the caller's own toys.
    flag: SupplierFlag | None  # Only ever the caller's own flag.


def _chain_supplier_ids(finisher_id: str) -> Select[tuple[str]]:
    """Suppliers reachable from the Finisher's toys.

    toy -> bom_line -> part_source (same part) -> factory -> supplier.
    """
    return (
        select(Factory.supplier_id)
        .join(PartSource, PartSource.factory_id == Factory.factory_id)
        .join(BomLine, BomLine.part_id == PartSource.part_id)
        .join(Toy, Toy.id == BomLine.toy_id)
        .where(Toy.finisher_id == finisher_id)
        .distinct()
    )


def list_suppliers(
    session: Session, finisher_id: str, include_all: bool = False
) -> list[SupplierRow]:
    """Suppliers in the Finisher's chain; with include_all, every supplier.

    "View all" exposes only supplier reference data (name, country). The
    in_my_chain mark and the flag say nothing about other Finishers.
    """
    in_chain = Supplier.supplier_id.in_(_chain_supplier_ids(finisher_id))
    query = (
        select(Supplier, in_chain, SupplierFlag)
        .outerjoin(
            SupplierFlag,
            # In the join condition, not a WHERE: unflagged suppliers stay.
            (SupplierFlag.supplier_id == Supplier.supplier_id)
            & (SupplierFlag.finisher_id == finisher_id),
        )
        .order_by(Supplier.supplier_id)
    )
    if not include_all:
        query = query.where(in_chain)
    return [
        SupplierRow(supplier=supplier, in_my_chain=bool(mine), flag=flag)
        for supplier, mine, flag in session.execute(query)
    ]


def get_supplier(
    session: Session, finisher_id: str, supplier_id: str
) -> Supplier | None:
    """A supplier in the Finisher's chain, or None.

    The lookup for any write (e.g. flagging, Phase 8): a Finisher acts only on
    suppliers that affect its own toys, even though "view all" lists others.
    """
    return session.scalar(
        select(Supplier).where(
            Supplier.supplier_id == supplier_id,
            Supplier.supplier_id.in_(_chain_supplier_ids(finisher_id)),
        )
    )


def _get_flag(
    session: Session, finisher_id: str, supplier_id: str
) -> SupplierFlag | None:
    return session.scalar(
        select(SupplierFlag).where(
            SupplierFlag.finisher_id == finisher_id,
            SupplierFlag.supplier_id == supplier_id,
        )
    )


def flag_supplier(
    session: Session,
    finisher_id: str,
    supplier_id: str,
    flagged_by: str,
    note: str | None,
) -> SupplierFlag | None:
    """Flag a supplier in the Finisher's chain and commit; None if not in it.

    Idempotent: an existing flag is returned unchanged, so a retry or a
    double click is safe. Editing a flag is out of scope (Phase 10).
    """
    if get_supplier(session, finisher_id, supplier_id) is None:
        return None
    existing = _get_flag(session, finisher_id, supplier_id)
    if existing is not None:
        return existing
    flag = SupplierFlag(
        finisher_id=finisher_id,
        supplier_id=supplier_id,
        flagged_at=datetime.now(UTC),
        flagged_by=flagged_by,
        note=note,
    )
    session.add(flag)
    try:
        session.commit()
    except IntegrityError:
        # A concurrent request flagged it first: theirs is the flag.
        session.rollback()
        return _get_flag(session, finisher_id, supplier_id)
    return flag


@dataclass(frozen=True)
class AffectedPath:
    """One way a toy reaches a flagged supplier: part -> factory -> supplier."""

    part: Part
    quantity: int  # Of this part per toy.
    factory: Factory
    supplier: Supplier
    flag: SupplierFlag  # The caller's own flag on the supplier.
    # The part's other suppliers the caller has not flagged (dual-sourced, Q2).
    alternatives: tuple[Supplier, ...]


@dataclass(frozen=True)
class AffectedToy:
    toy: Toy
    paths: list[AffectedPath]  # By part ID, then factory ID; never empty.
    status: ToyStatus | None  # The caller's; None means "orders halted".


def _own_flag(finisher_id: str) -> ColumnElement[bool]:
    """Join condition: the Finisher's own flag on the joined supplier."""
    return (SupplierFlag.supplier_id == Supplier.supplier_id) & (
        SupplierFlag.finisher_id == finisher_id
    )


def _flagged_part_ids(finisher_id: str) -> Select[tuple[str]]:
    """Parts with at least one source made for a supplier the Finisher flagged."""
    return (
        select(PartSource.part_id)
        .join(Factory, Factory.factory_id == PartSource.factory_id)
        .join(Supplier, Supplier.supplier_id == Factory.supplier_id)
        .join(SupplierFlag, _own_flag(finisher_id))
        # Self-contained: an outer query joining the same tables would
        # otherwise correlate them into this subquery.
        .correlate(None)
    )


def _affected_toy_ids(finisher_id: str) -> Select[tuple[int]]:
    """The Finisher's toys that use a part with a flagged source."""
    return (
        select(BomLine.toy_id)
        .join(Toy, Toy.id == BomLine.toy_id)
        .where(
            Toy.finisher_id == finisher_id,
            BomLine.part_id.in_(_flagged_part_ids(finisher_id)),
        )
        .correlate(None)
    )


def list_affected_toys(session: Session, finisher_id: str) -> list[AffectedToy]:
    """The Finisher's toys that use a part made for a supplier it flagged.

    Only the Finisher's own flags count. A part with any flagged source makes
    the toy affected: the data does not say which source supplied which units.
    One statement: every source of each such part, with the caller's flag or
    NULL; flagged sources become paths, unflagged ones their alternatives.
    """
    own_flag = _own_flag(finisher_id)
    flagged_parts = _flagged_part_ids(finisher_id)
    rows = session.execute(
        select(Toy, ToyStatus, BomLine, Part, Factory, Supplier, SupplierFlag)
        .outerjoin(
            ToyStatus,
            (ToyStatus.toy_id == Toy.id) & (ToyStatus.finisher_id == finisher_id),
        )
        .join(BomLine, BomLine.toy_id == Toy.id)
        .join(Part, Part.part_id == BomLine.part_id)
        .join(PartSource, PartSource.part_id == Part.part_id)
        .join(Factory, Factory.factory_id == PartSource.factory_id)
        .join(Supplier, Supplier.supplier_id == Factory.supplier_id)
        .outerjoin(SupplierFlag, own_flag)
        .where(Toy.finisher_id == finisher_id, Part.part_id.in_(flagged_parts))
        .order_by(Toy.toy_code, Part.part_id, Factory.factory_id)
    )

    affected = []
    # Rows arrive sorted by toy, then part, so groupby sees each group once.
    for (toy, toy_status), toy_rows in groupby(
        rows, key=lambda row: (row.Toy, row.ToyStatus)
    ):
        paths = []
        for line, part_rows in groupby(toy_rows, key=lambda row: row.BomLine):
            sources = list(part_rows)
            alternatives = tuple(
                {
                    row.Supplier.supplier_id: row.Supplier
                    for row in sources
                    if row.SupplierFlag is None
                }.values()
            )
            paths += [
                AffectedPath(
                    part=row.Part,
                    quantity=line.quantity,
                    factory=row.Factory,
                    supplier=row.Supplier,
                    flag=row.SupplierFlag,
                    alternatives=alternatives,
                )
                for row in sources
                if row.SupplierFlag is not None
            ]
        affected.append(AffectedToy(toy=toy, paths=paths, status=toy_status))
    return affected


def set_toy_status(
    session: Session,
    finisher_id: str,
    toy_id: int,
    status: RecallStatus,
    updated_by: str,
) -> ToyStatus | None:
    """Set the recall status of one of the Finisher's affected toys and commit.

    None if the toy is not the Finisher's or is not affected by its flags:
    only affected toys have a status. Any status may follow any other.
    """
    affected = session.scalar(
        select(Toy.id).where(
            Toy.id == toy_id,
            Toy.finisher_id == finisher_id,
            Toy.id.in_(_affected_toy_ids(finisher_id)),
        )
    )
    if affected is None:
        return None
    for _attempt in range(2):
        row = session.get(ToyStatus, toy_id) or ToyStatus(
            toy_id=toy_id, finisher_id=finisher_id
        )
        row.status = status
        row.updated_at = datetime.now(UTC)
        row.updated_by = updated_by
        session.add(row)
        try:
            session.commit()
            return row
        except IntegrityError:
            # A concurrent request created the row first: update theirs.
            session.rollback()
    raise RuntimeError(f"could not save the status of toy {toy_id}")


@dataclass(frozen=True)
class ExposureSummary:
    affected_toys: int
    total_toys: int  # The Finisher's toys.
    affected_parts: int  # Distinct parts on the affected toys' paths.
    total_parts: int  # Distinct parts in the Finisher's toys.
    flagged_suppliers: int  # Distinct suppliers on those paths.
    total_suppliers: int  # Suppliers in the Finisher's chain.
    by_status: dict[RecallStatus, int]  # Affected toys per status; all present.


def summarize_exposure(session: Session, finisher_id: str) -> ExposureSummary:
    """The Finisher's exposure in numbers (specs/2026-12-08-exposure-summary).

    The affected numbers are counted from list_affected_toys, the same trace
    the Affected toys page shows, so the two cannot disagree. Every flagged
    supplier is on some path, as a flag is only possible inside the chain.
    """
    affected = list_affected_toys(session, finisher_id)
    paths = [path for toy in affected for path in toy.paths]
    by_status = dict.fromkeys(RecallStatus, 0)
    for toy in affected:
        status = toy.status.status if toy.status else RecallStatus.ORDERS_HALTED
        by_status[RecallStatus(status)] += 1

    total_toys = session.scalar(
        select(func.count()).select_from(Toy).where(Toy.finisher_id == finisher_id)
    )
    total_parts = session.scalar(
        select(func.count(distinct(BomLine.part_id)))
        .join(Toy, Toy.id == BomLine.toy_id)
        .where(Toy.finisher_id == finisher_id)
    )
    total_suppliers = session.scalar(
        select(func.count()).select_from(_chain_supplier_ids(finisher_id).subquery())
    )
    return ExposureSummary(
        affected_toys=len(affected),
        total_toys=total_toys or 0,
        affected_parts=len({path.part.part_id for path in paths}),
        total_parts=total_parts or 0,
        flagged_suppliers=len({path.supplier.supplier_id for path in paths}),
        total_suppliers=total_suppliers or 0,
        by_status=by_status,
    )


def unflag_supplier(session: Session, finisher_id: str, supplier_id: str) -> bool:
    """Remove the Finisher's flag and commit; False if it has no such flag.

    In the same transaction, the Finisher's toy statuses for toys no longer
    affected by any of its flags are deleted, so a later flag starts afresh.
    A toy still affected through another flag keeps its status.
    """
    flag = _get_flag(session, finisher_id, supplier_id)
    if flag is None:
        return False
    session.delete(flag)
    session.flush()  # The affected-toys subquery below must not see the flag.
    session.execute(
        delete(ToyStatus).where(
            ToyStatus.finisher_id == finisher_id,
            ToyStatus.toy_id.not_in(_affected_toy_ids(finisher_id)),
        )
    )
    session.commit()
    return True


def flags_by_supplier(session: Session, finisher_id: str) -> dict[str, SupplierFlag]:
    """The Finisher's own flags, keyed by supplier ID."""
    return {
        flag.supplier_id: flag
        for flag in session.scalars(
            select(SupplierFlag).where(SupplierFlag.finisher_id == finisher_id)
        )
    }
