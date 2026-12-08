"""Load the source CSVs into the normalized schema.

Rules come from specs/2026-12-07-data-discovery/data-quirks.md (Q1 to Q8).
Any row that breaks a rule raises SeedError naming the file, line and rule.
"""

import csv
import re
import sys
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from sqlalchemy import Connection, Engine, func, inspect, select
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.config import settings
from app.db import Base, engine
from app.models import (
    BomLine,
    Factory,
    Finisher,
    Part,
    PartSource,
    Supplier,
    SupplierFlag,
    Toy,
    User,
)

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
    "toys.csv": [
        "toy_id",
        "toy_name",
        "finisher_id",
        "retail_price_usd",
        "units_per_year",
    ],
    "bill_of_materials.csv": ["toy_id", "part_id", "quantity"],
}

MONEY = re.compile(r"\d+(\.\d{1,2})?")
POSITIVE_INT = re.compile(r"[1-9]\d*")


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


def positive_int(file: str, line: int, row: Row, column: str) -> int:
    value = required(file, line, row, column)
    if not POSITIVE_INT.fullmatch(value):
        raise SeedError(file, line, f"{column} {value!r} is not a positive integer")
    return int(value)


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


def user_email(finisher_id: str) -> str:
    """The seeded login for a Finisher, e.g. FIN-001 -> fin-001@tract.local."""
    return f"{finisher_id.lower()}@tract.local"


def load_users(session: Session, finisher_ids: set[str], password: str) -> None:
    """One user per Finisher, all with the seed password (specs/2026-12-07-auth)."""
    for finisher_id in sorted(finisher_ids):
        session.add(
            User(
                email=user_email(finisher_id),
                finisher_id=finisher_id,
                password_hash=hash_password(password),
            )
        )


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


def load_toys(
    session: Session, data_dir: Path, finisher_ids: set[str]
) -> dict[str, list[Toy]]:
    """One toy record per row, even when a toy_id repeats (Q1).

    Returns toy_code -> its records, used to expand the bill of materials.
    """
    file = "toys.csv"
    by_code: dict[str, list[Toy]] = {}
    seen: set[tuple[str, str]] = set()
    for line, row in read_csv(data_dir, file):
        toy_code = required(file, line, row, "toy_id")
        finisher_id = required(file, line, row, "finisher_id")
        if finisher_id not in finisher_ids:
            raise SeedError(file, line, f"unknown finisher_id {finisher_id}")
        check_unique(file, line, seen, (toy_code, finisher_id), "toy for finisher")
        toy = Toy(
            toy_code=toy_code,
            finisher_id=finisher_id,
            name=required(file, line, row, "toy_name"),
            retail_price_cents=cents(file, line, row, "retail_price_usd"),
            units_per_year=positive_int(file, line, row, "units_per_year"),
        )
        session.add(toy)
        by_code.setdefault(toy_code, []).append(toy)
    return by_code


def load_bom(
    session: Session,
    data_dir: Path,
    toys_by_code: dict[str, list[Toy]],
    part_ids: set[str],
) -> None:
    """Copy each parts-list row to every toy record with that toy_code (Q1)."""
    file = "bill_of_materials.csv"
    session.flush()  # Assigns toy.id to the toys added by load_toys.
    seen: set[tuple[str, str]] = set()
    for line, row in read_csv(data_dir, file):
        toy_code = required(file, line, row, "toy_id")
        part_id = required(file, line, row, "part_id")
        if toy_code not in toys_by_code:
            raise SeedError(file, line, f"unknown toy_id {toy_code}")
        if part_id not in part_ids:
            raise SeedError(file, line, f"unknown part_id {part_id}")
        check_unique(file, line, seen, (toy_code, part_id), "toy and part pair")
        quantity = positive_int(file, line, row, "quantity")
        for toy in toys_by_code[toy_code]:
            session.add(BomLine(toy_id=toy.id, part_id=part_id, quantity=quantity))


TABLES = [
    "finisher",
    "user",
    "supplier",
    "factory",
    "part",
    "part_source",
    "toy",
    "bom_line",
    "supplier_flag",
    "toy_status",
]


@dataclass(frozen=True)
class SeedReport:
    counts: dict[str, int]  # Rows per table after the seed.
    removed_flags: int  # Flags dropped with the old tables: a reseed resets them.


def count_flags(connection: Connection) -> int:
    """Flags in the database, 0 before the table exists (first seed)."""
    if not inspect(connection).has_table(SupplierFlag.__tablename__):
        return 0
    return connection.scalar(select(func.count()).select_from(SupplierFlag))


def seed(data_dir: Path, engine: Engine) -> SeedReport:
    """Drop, recreate and load all tables in one transaction; report row counts.

    Flags are dropped with the rest (specs/2026-12-07-flag-supplier), and the
    report says how many. On a SeedError the transaction rolls back and the
    database is unchanged, flags included.
    """
    with engine.begin() as connection:
        removed_flags = count_flags(connection)
        Base.metadata.drop_all(connection)
        Base.metadata.create_all(connection)
        with Session(bind=connection) as session:
            finisher_ids = load_finishers(session, data_dir)
            load_users(session, finisher_ids, settings.seed_password)
            supplier_ids = load_suppliers(session, data_dir)
            supplier_of = load_factories(session, data_dir, supplier_ids)
            part_ids = load_parts(session, data_dir, supplier_of)
            toys_by_code = load_toys(session, data_dir, finisher_ids)
            load_bom(session, data_dir, toys_by_code, part_ids)
            session.flush()
        tables = Base.metadata.tables
        counts = {
            name: connection.scalar(select(func.count()).select_from(tables[name]))
            for name in TABLES
        }
        return SeedReport(counts=counts, removed_flags=removed_flags)


def main() -> int:
    try:
        report = seed(settings.data_dir, engine)
    except SeedError as error:
        print(f"Import failed, nothing was written: {error}", file=sys.stderr)
        return 1
    print(f"Seeded {settings.database_url} from {settings.data_dir}")
    flags = "flag" if report.removed_flags == 1 else "flags"
    print(f"  Removed {report.removed_flags} {flags} (a reseed resets all flags)")
    for table, count in report.counts.items():
        print(f"  {table:<13} {count:>6}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
