"""Database engine and session dependency."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Create the configured engine lazily, once per process."""
    url = get_settings().database_url
    options = {"check_same_thread": False} if url.startswith("sqlite:") else {}
    return create_engine(url, connect_args=options)


def get_session() -> Iterator[Session]:
    """Provide a request-scoped session and close it after use."""
    with Session(get_engine()) as session:
        yield session