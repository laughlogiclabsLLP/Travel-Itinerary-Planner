"""Exercise the command's transaction and database safety checks."""

from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app import seed
from app.db.base import Base
from app.models import Trip, User


def test_command_rejects_nonlocal_before_connecting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(seed, "get_settings", lambda: SimpleNamespace(database_url="sqlite:///other"))

    def fail_if_called() -> None:
        pytest.fail("Unsafe database must not be opened")

    monkeypatch.setattr(seed, "get_engine", fail_if_called)
    assert seed.main() == 1


def test_command_creates_then_preserves_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(seed, "get_settings", lambda: SimpleNamespace(database_url="test"))
    monkeypatch.setattr(seed, "require_local_demo_database", lambda url: None)
    monkeypatch.setattr(seed, "get_engine", lambda: engine)
    try:
        with Session(engine) as session:
            assert seed.main() == 0
            assert seed.main() == 0
            assert session.scalar(select(func.count()).select_from(User)) == 1
            assert session.scalar(select(func.count()).select_from(Trip)) == 1
    finally:
        engine.dispose()