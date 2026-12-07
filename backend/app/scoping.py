"""Every query that touches Finisher data, each scoped by a required finisher_id.

Routes get the finisher_id only from the CurrentFinisherId dependency and read
Finisher data only through these functions (specs/2026-12-07-isolation).
A record outside the caller's scope is returned as None, never as an error
that would reveal it exists; routes turn None into a 404.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from app.models import BomLine, Factory, Part, PartSource, Supplier, Toy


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
    in_my_chain mark says nothing about other Finishers.
    """
    in_chain = Supplier.supplier_id.in_(_chain_supplier_ids(finisher_id))
    query = select(Supplier, in_chain).order_by(Supplier.supplier_id)
    if not include_all:
        query = query.where(in_chain)
    return [
        SupplierRow(supplier=supplier, in_my_chain=bool(mine))
        for supplier, mine in session.execute(query)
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
