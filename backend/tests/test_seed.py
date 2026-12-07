from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

import app.seed
from app.auth import verify_password
from app.models import SupplierFlag, Toy, User
from app.seed import SeedError, seed

REAL_DATA_DIR = Path(__file__).resolve().parents[2] / "data"

FIXTURE_COUNTS = {
    "finisher": 2,
    "user": 2,
    "supplier": 4,
    "factory": 5,
    "part": 4,
    "part_source": 5,
    "toy": 3,
    "bom_line": 7,
    "supplier_flag": 0,
    "toy_status": 0,
}

# From specs/2026-12-07-data-discovery/schema.md.
REAL_COUNTS = {
    "finisher": 8,
    "user": 8,
    "supplier": 50,
    "factory": 232,
    "part": 400,
    "part_source": 422,
    "toy": 305,
    "bom_line": 10648,
    "supplier_flag": 0,
    "toy_status": 0,
}


def test_seed_returns_counts(engine, valid_dir):
    assert seed(valid_dir, engine).counts == FIXTURE_COUNTS


def test_reseeding_gives_identical_counts(engine, valid_dir):
    first = seed(valid_dir, engine)
    second = seed(valid_dir, engine)
    assert first.counts == second.counts == FIXTURE_COUNTS


def test_failed_seed_leaves_existing_database_unchanged(engine, valid_dir, broken_copy):
    seed(valid_dir, engine)
    with engine.connect() as conn:
        before = conn.execute(select(Toy.id, Toy.toy_code)).all()

    # The bill of materials loads last, so this fails after the tables were
    # dropped, recreated and partly filled: all of that must roll back.
    data_dir = broken_copy("bill_of_materials.csv", ",12", ",0")
    with pytest.raises(SeedError, match="quantity"):
        seed(data_dir, engine)

    with engine.connect() as conn:
        assert conn.execute(select(Toy.id, Toy.toy_code)).all() == before
    assert seed(valid_dir, engine).counts == FIXTURE_COUNTS


def test_main_prints_report(engine, valid_dir, monkeypatch, capsys):
    monkeypatch.setattr(app.seed, "engine", engine)
    monkeypatch.setattr(app.seed.settings, "data_dir", valid_dir)

    assert app.seed.main() == 0
    lines = capsys.readouterr().out.splitlines()
    assert "Removed 0 flags (a reseed resets all flags)" in lines[1]
    assert lines[-3].split() == ["bom_line", "7"]
    assert lines[-2].split() == ["supplier_flag", "0"]
    assert lines[-1].split() == ["toy_status", "0"]


def test_main_reports_failure(engine, broken_copy, monkeypatch, capsys):
    monkeypatch.setattr(app.seed, "engine", engine)
    data_dir = broken_copy("parts.csv", "4.4", "0")
    monkeypatch.setattr(app.seed.settings, "data_dir", data_dir)

    assert app.seed.main() == 1
    err = capsys.readouterr().err
    assert "Import failed, nothing was written: parts.csv, line 2:" in err


@pytest.mark.skipif(not REAL_DATA_DIR.is_dir(), reason="data/ is not present")
def test_real_data_counts(engine):
    assert seed(REAL_DATA_DIR, engine).counts == REAL_COUNTS
    assert seed(REAL_DATA_DIR, engine).counts == REAL_COUNTS


def test_seed_creates_one_user_per_finisher(engine, valid_dir, monkeypatch):
    monkeypatch.setattr(app.seed.settings, "seed_password", "s3cret-pass")
    seed(valid_dir, engine)

    with Session(engine) as session:
        users = session.scalars(select(User).order_by(User.email)).all()
        assert [(u.email, u.finisher_id) for u in users] == [
            ("fin-001@tract.local", "FIN-001"),
            ("fin-002@tract.local", "FIN-002"),
        ]
        for user in users:
            assert "s3cret-pass" not in user.password_hash
            assert verify_password("s3cret-pass", user.password_hash)


def add_flag(engine) -> None:
    with Session(engine) as session:
        session.add(
            SupplierFlag(
                finisher_id="FIN-001",
                supplier_id="SUP-001",
                flagged_at=datetime.now(UTC),
                flagged_by="fin-001@tract.local",
            )
        )
        session.commit()


def test_first_seed_removes_no_flags(engine, valid_dir):
    assert seed(valid_dir, engine).removed_flags == 0


def test_reseed_removes_flags_and_reports_them(engine, valid_dir):
    seed(valid_dir, engine)
    add_flag(engine)

    report = seed(valid_dir, engine)

    assert report.removed_flags == 1
    assert report.counts["supplier_flag"] == 0


def test_main_reports_removed_flags(engine, valid_dir, monkeypatch, capsys):
    monkeypatch.setattr(app.seed, "engine", engine)
    monkeypatch.setattr(app.seed.settings, "data_dir", valid_dir)
    seed(valid_dir, engine)
    add_flag(engine)

    assert app.seed.main() == 0
    out = capsys.readouterr().out
    assert "Removed 1 flag (a reseed resets all flags)" in out


def test_failed_seed_keeps_flags(engine, valid_dir, broken_copy):
    seed(valid_dir, engine)
    add_flag(engine)

    with pytest.raises(SeedError):
        seed(broken_copy("bill_of_materials.csv", ",12", ",0"), engine)

    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(SupplierFlag)) == 1
