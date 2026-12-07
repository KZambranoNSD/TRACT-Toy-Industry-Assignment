from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


def make_engine(url: str) -> Engine:
    """Create an engine. SQLite gets foreign keys and transactional DDL."""
    engine = create_engine(url)
    if engine.dialect.name == "sqlite":
        event.listen(engine, "connect", _configure_sqlite_connection)
        event.listen(engine, "begin", _begin_sqlite_transaction)
    return engine


def _configure_sqlite_connection(dbapi_connection, _connection_record) -> None:
    # SQLite ignores foreign keys unless this is set on every connection.
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
    # Stop the sqlite3 driver from managing transactions itself: by default it
    # commits DROP/CREATE TABLE immediately, so a failed seed could not roll back.
    dbapi_connection.isolation_level = None


def _begin_sqlite_transaction(connection) -> None:
    # With the driver's handling off, SQLAlchemy starts each transaction itself
    # (the recipe in SQLAlchemy's SQLite dialect docs).
    connection.exec_driver_sql("BEGIN")


engine = make_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one session per request, closed afterwards."""
    with SessionLocal() as session:
        yield session
