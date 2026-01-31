"""Verify trip migration preserves existing authentication data."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from app.core.config import get_settings


def test_trip_migration_preserves_existing_user_and_refresh_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = f"sqlite:///{(tmp_path / 'trip-migration.sqlite3').as_posix()}"
    monkeypatch.setenv("TIP_DATABASE_URL", url)
    get_settings.cache_clear()
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    engine = create_engine(url)
    try:
        command.upgrade(config, "0003_refresh_tokens")
        with engine.begin() as conn:
            conn.execute(text(
                "INSERT INTO users (id, email, display_name, password_hash, role) "
                "VALUES (1, 'legacy@example.test', 'Legacy', 'hash', 'user')"
            ))
            conn.execute(text(
                "INSERT INTO refresh_tokens "
                "(id, user_id, token_hash, family_id, expires_at, revoked) "
                "VALUES (1, 1, 'token-hash', 'family', 2000000000, 1)"
            ))
            users_before = conn.execute(text("SELECT * FROM users")).all()
            tokens_before = conn.execute(text("SELECT * FROM refresh_tokens")).all()

        command.upgrade(config, "0004_trips")
        with engine.begin() as conn:
            assert conn.execute(text("SELECT * FROM users")).all() == users_before
            assert conn.execute(text("SELECT * FROM refresh_tokens")).all() == tokens_before
            conn.execute(text(
                "INSERT INTO trips "
                "(id, owner_id, title, destination, start_date, end_date, currency) "
                "VALUES (1, 1, 'Trip', 'Paris', '2027-03-01', '2027-03-05', 'EUR')"
            ))
            assert conn.execute(text("SELECT count(*) FROM trips")).scalar_one() == 1

        command.downgrade(config, "0003_refresh_tokens")
        assert "trips" not in inspect(engine).get_table_names()
        with engine.connect() as conn:
            assert conn.execute(text("SELECT * FROM users")).all() == users_before
            assert conn.execute(text("SELECT * FROM refresh_tokens")).all() == tokens_before
            assert conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == (
                "0003_refresh_tokens"
            )
    finally:
        engine.dispose()
        get_settings.cache_clear()