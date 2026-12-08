"""Normalized schema, as defined in specs/2026-12-07-data-discovery/schema.md.

Trace path: finisher -> toy -> bom_line -> part -> part_source -> factory -> supplier.
"""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Finisher(Base):
    __tablename__ = "finisher"

    finisher_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    hq_country: Mapped[str]

    toys: Mapped[list["Toy"]] = relationship(back_populates="finisher")
    users: Mapped[list["User"]] = relationship(back_populates="finisher")


class User(Base):
    """A login. Belongs to exactly one Finisher (specs/2026-12-07-auth)."""

    __tablename__ = "user"

    user_id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    finisher_id: Mapped[str] = mapped_column(
        ForeignKey("finisher.finisher_id"), index=True
    )
    password_hash: Mapped[str]  # scrypt$n$r$p$salt$hash, never plain text.

    finisher: Mapped[Finisher] = relationship(back_populates="users")


class Supplier(Base):
    __tablename__ = "supplier"

    supplier_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    hq_country: Mapped[str]

    factories: Mapped[list["Factory"]] = relationship(back_populates="supplier")


class Factory(Base):
    __tablename__ = "factory"

    factory_id: Mapped[str] = mapped_column(primary_key=True)
    supplier_id: Mapped[str] = mapped_column(
        ForeignKey("supplier.supplier_id"), index=True
    )
    name: Mapped[str]  # Not unique: different plants share names (Q6).
    address_line: Mapped[str | None]  # NULL when missing in the CSV (Q3).
    city: Mapped[str | None]
    country: Mapped[str]

    supplier: Mapped[Supplier] = relationship(back_populates="factories")
    part_sources: Mapped[list["PartSource"]] = relationship(back_populates="factory")


class Part(Base):
    __tablename__ = "part"

    part_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]  # Not unique: names are generic categories (Q7).

    sources: Mapped[list["PartSource"]] = relationship(back_populates="part")
    bom_lines: Mapped[list["BomLine"]] = relationship(back_populates="part")


class PartSource(Base):
    """Who makes a part, where, and at what cost. A part can have several (Q2)."""

    __tablename__ = "part_source"
    __table_args__ = (
        UniqueConstraint("part_id", "factory_id"),
        CheckConstraint("unit_cost_cents > 0", name="unit_cost_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    part_id: Mapped[str] = mapped_column(ForeignKey("part.part_id"), index=True)
    factory_id: Mapped[str] = mapped_column(
        ForeignKey("factory.factory_id"), index=True
    )
    unit_cost_cents: Mapped[int]

    part: Mapped[Part] = relationship(back_populates="sources")
    factory: Mapped[Factory] = relationship(back_populates="part_sources")


class Toy(Base):
    """One record per toys.csv row; a toy_code can belong to two Finishers (Q1)."""

    __tablename__ = "toy"
    __table_args__ = (
        UniqueConstraint("toy_code", "finisher_id"),
        CheckConstraint("retail_price_cents > 0", name="retail_price_positive"),
        CheckConstraint("units_per_year > 0", name="units_per_year_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    toy_code: Mapped[str]
    finisher_id: Mapped[str] = mapped_column(
        ForeignKey("finisher.finisher_id"), index=True
    )
    name: Mapped[str]
    retail_price_cents: Mapped[int]
    units_per_year: Mapped[int]

    finisher: Mapped[Finisher] = relationship(back_populates="toys")
    bom_lines: Mapped[list["BomLine"]] = relationship(back_populates="toy")


class BomLine(Base):
    """One line of a toy's parts list (bill of materials)."""

    __tablename__ = "bom_line"
    __table_args__ = (CheckConstraint("quantity > 0", name="quantity_positive"),)

    toy_id: Mapped[int] = mapped_column(ForeignKey("toy.id"), primary_key=True)
    part_id: Mapped[str] = mapped_column(
        ForeignKey("part.part_id"), primary_key=True, index=True
    )
    quantity: Mapped[int]

    toy: Mapped[Toy] = relationship(back_populates="bom_lines")
    part: Mapped[Part] = relationship(back_populates="bom_lines")


NOTE_MAX_LENGTH = 500


class SupplierFlag(Base):
    """A Finisher's flag on a supplier in its chain (specs/2026-12-07-flag-supplier).

    One per Finisher and supplier: two Finishers flag a shared supplier
    independently, and neither sees the other's flag.
    """

    __tablename__ = "supplier_flag"
    __table_args__ = (
        UniqueConstraint("finisher_id", "supplier_id"),
        CheckConstraint(f"length(note) <= {NOTE_MAX_LENGTH}", name="note_max_length"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    finisher_id: Mapped[str] = mapped_column(
        ForeignKey("finisher.finisher_id"), index=True
    )
    supplier_id: Mapped[str] = mapped_column(ForeignKey("supplier.supplier_id"))
    flagged_at: Mapped[datetime]  # UTC; SQLite stores it without the offset.
    flagged_by: Mapped[str]  # The user's email: users are rebuilt on reseed.
    note: Mapped[str | None]


class RecallStatus(StrEnum):
    """Where an affected toy is, in order (specs/2026-12-07-unflag-recall)."""

    ORDERS_HALTED = "orders_halted"  # The default: no toy_status row yet.
    RECALL_IN_PROGRESS = "recall_in_progress"
    RECALLED = "recalled"


class ToyStatus(Base):
    """A Finisher's recall status for one of its affected toys.

    A row exists only once a status was set; it is deleted when the toy is no
    longer affected by any of the Finisher's flags.
    """

    __tablename__ = "toy_status"
    __table_args__ = (
        CheckConstraint(
            "status IN ({})".format(", ".join(f"'{s}'" for s in RecallStatus)),
            name="status_known",
        ),
    )

    toy_id: Mapped[int] = mapped_column(ForeignKey("toy.id"), primary_key=True)
    finisher_id: Mapped[str] = mapped_column(
        ForeignKey("finisher.finisher_id"), index=True
    )
    status: Mapped[str]  # A RecallStatus value.
    updated_at: Mapped[datetime]  # UTC; SQLite stores it without the offset.
    updated_by: Mapped[str]  # The user's email: users are rebuilt on reseed.
