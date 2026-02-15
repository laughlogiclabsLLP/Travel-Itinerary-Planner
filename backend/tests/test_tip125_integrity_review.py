"""Regression checks for itinerary preservation and migration integrity."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from threading import Event

import pytest
from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from sqlalchemy import Engine, create_engine, event, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import _enable_sqlite_foreign_keys
from app.models import Activity, ActivityCategory, ItineraryDay, Trip, User
from app.schemas.trip import TripPatch
from app.services.itinerary import sync_days
from app.services.trips import delete_trip, update_trip


def test_trip_delete_with_activities_and_sqlite_foreign_keys() -> None:
    engine = create_engine("sqlite://")
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            user = User(email="owner@example.test", display_name="Owner")
            session.add(user)
            session.flush()
            trip = Trip(owner_id=1, title="Trip", destination="Rome", currency="EUR",
                        start_date=date(2027, 5, 1), end_date=date(2027, 5, 1))
            trip.days.append(ItineraryDay(date=date(2027, 5, 1), activities=[
                Activity(title="Museum", category=ActivityCategory.SIGHTSEEING, position=0)
            ]))
            session.add(trip)
            session.commit()
            assert session.scalar(text("PRAGMA foreign_keys")) == 1
            delete_trip(session, trip)
            assert session.scalar(select(Activity.id)) is None
            assert session.scalar(select(ItineraryDay.id)) is None
    finally:
        engine.dispose()


def test_stale_date_patch_keeps_days_in_sync(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stale.sqlite3').as_posix()}")
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            session.add(User(email="owner@example.test", display_name="Owner"))
            session.flush()
            trip = Trip(owner_id=1, title="Trip", destination="Rome", currency="EUR",
                        start_date=date(2027, 5, 1), end_date=date(2027, 5, 3))
            trip.days = [ItineraryDay(date=date(2027, 5, day)) for day in (1, 2, 3)]
            session.add(trip)
            session.commit()
            trip_id = trip.id
        with Session(engine) as stale, Session(engine) as fresh:
            stale_trip = stale.get(Trip, trip_id)
            assert stale_trip is not None
            assert len(stale_trip.days) == 3
            fresh_trip = fresh.get(Trip, trip_id)
            assert fresh_trip is not None
            update_trip(fresh, fresh_trip, TripPatch(
                start_date=date(2027, 5, 2), end_date=date(2027, 5, 4)))
            update_trip(stale, stale_trip, TripPatch(end_date=date(2027, 5, 2)))
        with Session(engine) as session:
            trip = session.get(Trip, trip_id)
            assert trip is not None
            assert (trip.start_date, trip.end_date) == (date(2027, 5, 2), date(2027, 5, 2))
            assert [day.date for day in trip.days] == [date(2027, 5, 2)]
    finally:
        engine.dispose()


def test_migration_rejects_invalid_legacy_date_range(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = f"sqlite:///{(tmp_path / 'invalid.sqlite3').as_posix()}"
    monkeypatch.setenv("TIP_DATABASE_URL", url)
    get_settings.cache_clear()
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    engine = create_engine(url)
    try:
        command.upgrade(config, "0004_trips")
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO users (id, email, display_name, role) "
                              "VALUES (1, 'user@example.test', 'User', 'user')"))
            conn.execute(text("INSERT INTO trips (id, owner_id, title, destination, start_date, "
                              "end_date, currency) VALUES (1, 1, 'Trip', 'Rome', "
                              "'2027-05-03', '2027-05-01', 'EUR')"))
        with pytest.raises(ValueError, match="(?i)(invalid|date|range)"):
            command.upgrade(config, "head")
        assert "itinerary_days" not in inspect(engine).get_table_names()
        with engine.begin() as conn:
            assert conn.scalar(text("SELECT version_num FROM alembic_version")) == "0004_trips"
            conn.execute(text("UPDATE trips SET end_date = '2027-05-04' WHERE id = 1"))
        command.upgrade(config, "head")
        with engine.connect() as conn:
            assert conn.scalar(text("SELECT count(*) FROM itinerary_days")) == 2
    finally:
        engine.dispose()
        get_settings.cache_clear()


def test_stale_loaded_collection_is_protected_by_foreign_key(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'guard.sqlite3').as_posix()}")
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            session.add(User(email="owner@example.test", display_name="Owner"))
            session.flush()
            trip = Trip(owner_id=1, title="Trip", destination="Rome", currency="EUR",
                        start_date=date(2027, 5, 1), end_date=date(2027, 5, 2))
            trip.days = [ItineraryDay(date=date(2027, 5, day)) for day in (1, 2)]
            session.add(trip)
            session.commit()
            trip_id, day_id = trip.id, trip.days[1].id
        with Session(engine) as stale, Session(engine) as fresh:
            trip = stale.get(Trip, trip_id)
            assert trip is not None
            assert trip.days[1].activities == []
            fresh.add(Activity(day_id=day_id, title="Museum",
                               category=ActivityCategory.SIGHTSEEING, position=0))
            fresh.commit()
            sync_days(trip, date(2027, 5, 1), date(2027, 5, 1))
            with pytest.raises(IntegrityError):
                stale.commit()
            stale.rollback()
        with Session(engine) as session:
            assert session.scalar(select(Activity.title)) == "Museum"
            assert len(list(session.scalars(select(ItineraryDay)))) == 2
    finally:
        engine.dispose()


def test_concurrent_date_patches_are_serialized(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'concurrent.sqlite3').as_posix()}")
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)
    locked, release, second_started, second_done = (Event() for _ in range(4))
    try:
        with Session(engine) as session:
            session.add(User(email="owner@example.test", display_name="Owner"))
            session.flush()
            trip = Trip(owner_id=1, title="Trip", destination="Rome", currency="EUR",
                        start_date=date(2027, 5, 1), end_date=date(2027, 5, 3))
            trip.days = [ItineraryDay(date=date(2027, 5, day)) for day in (1, 2, 3)]
            session.add(trip)
            session.commit()
            trip_id = trip.id

        def pause_first(conn: object, cursor: object, statement: str, parameters: object,
                        context: object, executemany: bool) -> None:
            if statement.lower().startswith("update trips set id=") and not locked.is_set():
                locked.set()
                if not release.wait(5):
                    raise TimeoutError("first update was not released")

        def patch(first: bool) -> None:
            with Session(engine) as session:
                trip = session.get(Trip, trip_id)
                assert trip is not None
                if not first:
                    second_started.set()
                data = (TripPatch(start_date=date(2027, 5, 2), end_date=date(2027, 5, 4))
                        if first else TripPatch(end_date=date(2027, 5, 2)))
                update_trip(session, trip, data)
                if not first:
                    second_done.set()

        event.listen(engine, "after_cursor_execute", pause_first)
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(patch, True)
                try:
                    assert locked.wait(5)
                    second = pool.submit(patch, False)
                    assert second_started.wait(5)
                    assert not second_done.wait(0.2)
                finally:
                    release.set()
                first.result(timeout=5)
                second.result(timeout=5)
        finally:
            event.remove(engine, "after_cursor_execute", pause_first)
        with Session(engine) as session:
            trip = session.get(Trip, trip_id)
            assert trip is not None
            assert (trip.start_date, trip.end_date) == (date(2027, 5, 2), date(2027, 5, 2))
            assert [day.date for day in trip.days] == [date(2027, 5, 2)]
    finally:
        engine.dispose()


def test_stale_empty_activity_collection_does_not_delete_new_activity(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'activity.sqlite3').as_posix()}")
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            session.add(User(email="owner@example.test", display_name="Owner"))
            session.flush()
            trip = Trip(owner_id=1, title="Trip", destination="Rome", currency="EUR",
                        start_date=date(2027, 5, 1), end_date=date(2027, 5, 2))
            trip.days = [ItineraryDay(date=date(2027, 5, day)) for day in (1, 2)]
            session.add(trip)
            session.commit()
            trip_id, day_id = trip.id, trip.days[1].id
        with Session(engine) as stale, Session(engine) as fresh:
            trip = stale.get(Trip, trip_id)
            assert trip is not None
            assert trip.days[1].activities == []
            fresh.add(Activity(day_id=day_id, title="Museum",
                               category=ActivityCategory.SIGHTSEEING, position=0))
            fresh.commit()
            with pytest.raises((IntegrityError, HTTPException)) as exc:
                update_trip(stale, trip, TripPatch(end_date=date(2027, 5, 1)))
            if isinstance(exc.value, HTTPException):
                assert exc.value.status_code == 409
            stale.rollback()
        with Session(engine) as session:
            assert session.scalar(select(Activity.title)) == "Museum"
            trip = session.get(Trip, trip_id)
            assert trip is not None
            assert trip.end_date == date(2027, 5, 2)
    finally:
        engine.dispose()


def test_migration_backfill_uses_bounded_batches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = f"sqlite:///{(tmp_path / 'batch.sqlite3').as_posix()}"
    monkeypatch.setenv("TIP_DATABASE_URL", url)
    get_settings.cache_clear()
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    engine = create_engine(url)
    inserts: list[int] = []

    def count_inserts(conn: object, cursor: object, statement: str, parameters: object,
                      context: object, executemany: bool) -> None:
        if statement.lower().startswith("insert into itinerary_days"):
            assert executemany
            assert isinstance(parameters, (list, tuple))
            inserts.append(len(parameters))

    try:
        command.upgrade(config, "0004_trips")
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO users (id, email, display_name, role) "
                              "VALUES (1, 'user@example.test', 'User', 'user')"))
            conn.execute(text("INSERT INTO trips (id, owner_id, title, destination, start_date, "
                              "end_date, currency) VALUES (1, 1, 'Trip', 'Rome', "
                              "'2027-01-01', '2029-12-31', 'EUR')"))
        event.listen(Engine, "before_cursor_execute", count_inserts)
        try:
            command.upgrade(config, "head")
        finally:
            event.remove(Engine, "before_cursor_execute", count_inserts)
        with engine.connect() as conn:
            assert conn.scalar(text("SELECT count(*) FROM itinerary_days")) == 1096
        assert len(inserts) <= 10
        assert sum(inserts) == 1096
        assert max(inserts) <= 500
    finally:
        engine.dispose()
        get_settings.cache_clear()