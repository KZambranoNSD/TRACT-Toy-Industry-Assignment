import shutil
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.db import Base, make_engine

VALID_DIR = Path(__file__).parent / "fixtures" / "valid"


@pytest.fixture
def engine(tmp_path):
    return make_engine(f"sqlite:///{tmp_path / 'test.db'}")


@pytest.fixture
def session(engine):
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def valid_dir() -> Path:
    return VALID_DIR


@pytest.fixture
def broken_copy(tmp_path):
    """Copy the valid fixtures and replace one exact text in one file."""

    def make(file: str, old: str, new: str) -> Path:
        target = tmp_path / "broken"
        shutil.copytree(VALID_DIR, target, dirs_exist_ok=True)
        path = target / file
        text = path.read_text(encoding="utf-8")
        assert text.count(old) == 1, f"{old!r} must occur once in {file}"
        path.write_text(text.replace(old, new), encoding="utf-8")
        return target

    return make
