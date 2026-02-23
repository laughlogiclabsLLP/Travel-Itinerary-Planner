"""Demo data must never be written to arbitrary configured databases."""

from pathlib import Path

import pytest

from app.core.config import PROJECT_ROOT
from app.services.seed_safety import require_local_demo_database


def test_default_database_is_allowed() -> None:
    path = (PROJECT_ROOT / "backend" / "itinerary.sqlite3").as_posix()
    require_local_demo_database(f"sqlite:///{path}")


@pytest.mark.parametrize(
    "url",
    [
        "not a database url",
        "sqlite://",
        "sqlite:///:memory:",
        "sqlite:///other.sqlite3",
        "sqlite:///backend/itinerary.sqlite3?mode=ro",
        "postgresql://localhost/production",
    ],
)
def test_nondefault_database_is_rejected(url: str) -> None:
    with pytest.raises(ValueError, match="default local SQLite"):
        require_local_demo_database(url)


def test_symlinked_default_database_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Path, "is_symlink", lambda self: True)
    path = (PROJECT_ROOT / "backend" / "itinerary.sqlite3").as_posix()
    with pytest.raises(ValueError, match="default local SQLite"):
        require_local_demo_database(f"sqlite:///{path}")