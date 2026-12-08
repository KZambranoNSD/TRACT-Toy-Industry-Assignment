import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import create_access_token
from app.db import Base, get_session, make_engine
from app.main import app
from app.models import User
from app.seed import seed, user_email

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


@pytest.fixture(scope="session")
def seeded_template(tmp_path_factory) -> Path:
    """The valid fixtures seeded once; scrypt makes seeding too slow per test."""
    path = tmp_path_factory.mktemp("seeded") / "template.db"
    seed(VALID_DIR, make_engine(f"sqlite:///{path}"))
    return path


@pytest.fixture
def seeded_engine(seeded_template, tmp_path):
    """A fresh copy of the seeded database for each test."""
    path = tmp_path / "seeded.db"
    shutil.copy(seeded_template, path)
    return make_engine(f"sqlite:///{path}")


@pytest.fixture
def client(seeded_engine):
    """A TestClient whose requests use the seeded test database."""

    def get_test_session():
        with Session(seeded_engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def finisher_headers(seeded_engine) -> dict[str, dict[str, str]]:
    """Bearer headers per Finisher, for the isolation test every endpoint needs.

    Tokens are signed directly for each seeded user rather than through
    /auth/login, whose scrypt check made this fixture the suite's main cost.
    Requests still pass the same token and user dependency; the login itself
    is tested in test_api_auth.py.
    """
    headers = {}
    with Session(seeded_engine) as session:
        for finisher_id in ("FIN-001", "FIN-002"):
            user_id = session.scalar(
                select(User.user_id).where(User.email == user_email(finisher_id))
            )
            token = create_access_token(user_id)
            headers[finisher_id] = {"Authorization": f"Bearer {token}"}
    return headers
