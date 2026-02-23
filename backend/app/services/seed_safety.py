"""Restrict demo-data seeding to the repository's local SQLite database."""

from pathlib import Path

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from app.core.config import PROJECT_ROOT


def require_local_demo_database(database_url: str) -> None:
    """Reject non-default, remote, in-memory, or specially configured databases."""
    try:
        url = make_url(database_url)
    except ArgumentError as exc:
        raise ValueError("Demo seed requires the default local SQLite database") from exc
    expected_path = PROJECT_ROOT / "backend" / "itinerary.sqlite3"
    expected = expected_path.resolve()
    if (
        url.drivername != "sqlite"
        or url.host is not None
        or url.query
        or not url.database
        or url.database == ":memory:"
        or expected_path.is_symlink()
        or Path(url.database).resolve() != expected
    ):
        raise ValueError("Demo seed requires the default local SQLite database")