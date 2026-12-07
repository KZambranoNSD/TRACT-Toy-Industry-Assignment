import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, get_session, make_engine
from app.main import app
from app.seed import seed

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
def finisher_headers(client) -> dict[str, dict[str, str]]:
    """Bearer headers per Finisher, for the isolation test every endpoint needs."""
    headers = {}
    for finisher_id in ("FIN-001", "FIN-002"):
        response = client.post(
            "/auth/login",
            json={
                "email": f"{finisher_id.lower()}@tract.local",
                "password": settings.seed_password,
            },
        )
        headers[finisher_id] = {
            "Authorization": f"Bearer {response.json()['access_token']}"
        }
    return headers
