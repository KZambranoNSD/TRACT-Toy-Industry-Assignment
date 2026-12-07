"""Load the source CSVs into the normalized schema.

Rules come from specs/2026-12-07-data-discovery/data-quirks.md (Q1 to Q8).
Any row that breaks a rule raises SeedError naming the file, line and rule.
"""

import csv
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import Factory, Finisher, Supplier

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
}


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
