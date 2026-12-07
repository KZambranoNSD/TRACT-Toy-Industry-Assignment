"""Load the source CSVs into the normalized schema.

Rules come from specs/2026-12-07-data-discovery/data-quirks.md (Q1 to Q8).
Any row that breaks a rule raises SeedError naming the file, line and rule.
"""

import csv
import re
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import Factory, Finisher, Part, PartSource, Supplier

Row = dict[str, str]

HEADERS = {
    "finishers.csv": ["finisher_id", "finisher_name", "hq_country"],
    "suppliers.csv": ["supplier_id", "supplier_name", "hq_country"],
    "factories.csv": [
        "factory_id",
        "supplier_id",
        "factory_name",
        "address_line",
        "city",
        "country",
    ],
    "parts.csv": ["part_id", "part_name", "supplier_id", "factory_id", "unit_cost_usd"],
}

MONEY = re.compile(r"\d+(\.\d{1,2})?")


class SeedError(Exception):
    """A source row breaks an import rule. Nothing is written."""

    def __init__(self, file: str, line: int | None, rule: str) -> None:
        self.file, self.line, self.rule = file, line, rule
        where = f"{file}, line {line}" if line is not None else file
        super().__init__(f"{where}: {rule}")


def read_csv(data_dir: Path, file: str) -> list[tuple[int, Row]]:
    """Return (line number, row) pairs; line 1 is the header."""
    path = data_dir / file
    if not path.is_file():
        raise SeedError(file, None, f"file not found in {data_dir}")
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != HEADERS[file]:
            raise SeedError(file, 1, f"expected header {HEADERS[file]}")
        rows = []
        for line, row in enumerate(reader, start=2):
            if None in row or None in row.values():
                raise SeedError(file, line, "wrong number of columns")
            rows.append((line, row))
        return rows


def required(file: str, line: int, row: Row, column: str) -> str:
    value = row[column].strip()
    if not value:
        raise SeedError(file, line, f"{column} is empty")
    return value


def optional(row: Row, column: str) -> str | None:
    """Empty values become NULL (Q3)."""
    return row[column].strip() or None


def cents(file: str, line: int, row: Row, column: str) -> int:
    """Money as integer cents: positive, at most 2 decimals, e.g. 4.4 -> 440 (Q8)."""
    value = required(file, line, row, column)
    if not MONEY.fullmatch(value):
        raise SeedError(
            file, line, f"{column} {value!r} is not money with <= 2 decimals"
        )
    amount = int(Decimal(value) * 100)
    if amount <= 0:
        raise SeedError(file, line, f"{column} must be positive")
    return amount


def check_unique(file: str, line: int, seen: set, key: object, what: str) -> None:
    if key in seen:
        raise SeedError(file, line, f"duplicate {what} {key}")
    seen.add(key)


def load_finishers(session: Session, data_dir: Path) -> set[str]:
    file = "finishers.csv"
    ids: set[str] = set()
    for line, row in read_csv(data_dir, file):
        finisher_id = required(file, line, row, "finisher_id")
        check_unique(file, line, ids, finisher_id, "finisher_id")
        session.add(
            Finisher(
                finisher_id=finisher_id,
                name=required(file, line, row, "finisher_name"),
                hq_country=required(file, line, row, "hq_country"),
            )
        )
    return ids


def load_suppliers(session: Session, data_dir: Path) -> set[str]:
    file = "suppliers.csv"
    ids: set[str] = set()
    for line, row in read_csv(data_dir, file):
        supplier_id = required(file, line, row, "supplier_id")
        check_unique(file, line, ids, supplier_id, "supplier_id")
        session.add(
            Supplier(
                supplier_id=supplier_id,
                name=required(file, line, row, "supplier_name"),
                hq_country=required(file, line, row, "hq_country"),
            )
        )
    return ids


def load_factories(
    session: Session, data_dir: Path, supplier_ids: set[str]
) -> dict[str, str]:
    """Return factory_id -> supplier_id, used to check parts.csv."""
    file = "factories.csv"
    supplier_of: dict[str, str] = {}
    for line, row in read_csv(data_dir, file):
        factory_id = required(file, line, row, "factory_id")
        if factory_id in supplier_of:
            raise SeedError(file, line, f"duplicate factory_id {factory_id}")
        supplier_id = required(file, line, row, "supplier_id")
        if supplier_id not in supplier_ids:
            raise SeedError(file, line, f"unknown supplier_id {supplier_id}")
        supplier_of[factory_id] = supplier_id
        session.add(
            Factory(
                factory_id=factory_id,
                supplier_id=supplier_id,
                name=required(file, line, row, "factory_name"),
                address_line=optional(row, "address_line"),
                city=optional(row, "city"),
                country=required(file, line, row, "country"),
            )
        )
    return supplier_of


def load_parts(
    session: Session, data_dir: Path, supplier_of: dict[str, str]
) -> set[str]:
    """One part per part_id, one part source per row (Q2). Returns the part IDs."""
    file = "parts.csv"
    names: dict[str, str] = {}
    sources: set[tuple[str, str]] = set()
    for line, row in read_csv(data_dir, file):
        part_id = required(file, line, row, "part_id")
        name = required(file, line, row, "part_name")
        factory_id = required(file, line, row, "factory_id")
        supplier_id = required(file, line, row, "supplier_id")

        if factory_id not in supplier_of:
            raise SeedError(file, line, f"unknown factory_id {factory_id}")
        # supplier_id is not stored; it must agree with the factory's supplier.
        if supplier_of[factory_id] != supplier_id:
            raise SeedError(
                file,
                line,
                f"supplier_id {supplier_id} differs from factory {factory_id}'s "
                f"supplier {supplier_of[factory_id]}",
            )
        if part_id in names and names[part_id] != name:
            raise SeedError(
                file, line, f"part {part_id} named {name!r}, earlier {names[part_id]!r}"
            )
        check_unique(file, line, sources, (part_id, factory_id), "part source")

        if part_id not in names:
            names[part_id] = name
            session.add(Part(part_id=part_id, name=name))
        session.add(
            PartSource(
                part_id=part_id,
                factory_id=factory_id,
                unit_cost_cents=cents(file, line, row, "unit_cost_usd"),
            )
        )
    return set(names)
