"""Migration backfills existing trips and supports downgrade."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings


def test_backfill_and_downgrade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    url = f"sqlite:///{(tmp_path / 'itinerary.sqlite3').as_posix()}"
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
                              "'2027-02-28', '2027-03-02', 'EUR')"))
        command.upgrade(config, "head")
        with engine.connect() as conn:
            rows = conn.execute(
                text("SELECT trip_id, date FROM itinerary_days ORDER BY date")
            ).all()
            assert rows == [(1, '2027-02-28'), (1, '2027-03-01'), (1, '2027-03-02')]
        with engine.begin() as conn:
            conn.execute(text("PRAGMA foreign_keys=ON"))
            conn.execute(text("INSERT INTO activities (day_id, title, category, position) "
                              "SELECT id, 'Museum', 'sightseeing', 0 FROM itinerary_days "
                              "WHERE date = '2027-02-28'"))
        with pytest.raises(IntegrityError), engine.begin() as conn:
            conn.execute(text("DELETE FROM itinerary_days WHERE date = '2027-02-28'"))
        with pytest.raises(IntegrityError), engine.begin() as conn:
            conn.execute(text("INSERT INTO itinerary_days (trip_id, date) "
                              "VALUES (1, '2027-02-28')"))
        command.downgrade(config, "0004_trips")
        assert "itinerary_days" not in inspect(engine).get_table_names()
        assert "activities" not in inspect(engine).get_table_names()
        with engine.connect() as conn:
            assert conn.execute(text("SELECT count(*) FROM trips")).scalar_one() == 1
    finally:
        engine.dispose()
        get_settings.cache_clear()