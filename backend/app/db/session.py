"""Database engine and session dependency."""

from collections.abc import Iterator
from functools import lru_cache
from sqlite3 import Connection as SQLiteConnection

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.pool import ConnectionPoolEntry, StaticPool

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Create the configured engine lazily, once per process."""
    url = get_settings().database_url
    is_sqlite = make_url(url).get_backend_name() == "sqlite"
    options = {"check_same_thread": False} if is_sqlite else {}
    parsed_url = make_url(url)
    if get_settings().env == "test" and is_sqlite and parsed_url.database in (None, "", ":memory:"):
        engine = create_engine(url, connect_args=options, poolclass=StaticPool)
    else:
        engine = create_engine(url, connect_args=options)
    if is_sqlite:
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    return engine


def _enable_sqlite_foreign_keys(
    connection: SQLiteConnection, connection_record: ConnectionPoolEntry
) -> None:
    """Enforce foreign keys on every new SQLite DBAPI connection."""
    cursor = connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def get_session() -> Iterator[Session]:
    """Provide a request-scoped session and close it after use."""
    with Session(get_engine()) as session:
        yield session