"""Exercise trip persistence through the configured application engine."""

from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_engine
from app.models import Trip, User


@pytest.fixture
def app_engine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    """Use the real engine factory with a disposable SQLite database."""
    monkeypatch.setenv("TIP_DATABASE_URL", f"sqlite:///{(tmp_path / 'app.sqlite3').as_posix()}")
    get_engine.cache_clear()
    get_settings.cache_clear()
    engine = get_engine()
    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()
        get_engine.cache_clear()
        get_settings.cache_clear()


def make_trip(owner_id: int) -> Trip:
    return Trip(
        owner_id=owner_id,
        title="Trip",
        destination="Paris",
        start_date=date(2027, 3, 1),
        end_date=date(2027, 3, 5),
        currency="EUR",
    )


def test_foreign_keys_enabled_for_each_application_connection(app_engine: Engine) -> None:
    with app_engine.connect() as first, app_engine.connect() as second:
        assert first.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
        assert second.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1

    with Session(app_engine) as session:
        session.add(make_trip(owner_id=999999))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        assert session.scalar(select(func.count()).select_from(Trip)) == 0


def test_trip_timestamps_and_rollback(app_engine: Engine) -> None:
    with Session(app_engine) as session:
        owner = User(email="trip-owner@example.test", display_name="Owner")
        session.add(owner)
        session.flush()
        trip = make_trip(owner.id)
        session.add(trip)
        session.commit()
        assert trip.created_at is not None
        assert trip.updated_at is not None
        created_at = trip.created_at

        # Set an old value to avoid relying on SQLite's one-second timestamp precision.
        trip.updated_at = datetime(2000, 1, 1)
        session.commit()
        trip.title = "Updated"
        session.commit()
        assert trip.created_at == created_at
        assert trip.updated_at > datetime(2000, 1, 1)
        updated_at = trip.updated_at

        trip.title = "Rolled back"
        session.flush()
        session.rollback()
        assert trip.title == "Updated"
        assert trip.created_at == created_at
        assert trip.updated_at == updated_at