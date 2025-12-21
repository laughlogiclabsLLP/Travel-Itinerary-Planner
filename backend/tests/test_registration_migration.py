"""Regression tests for existing users across registration migrations."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.core.config import get_settings


def test_legacy_user_upgrade_and_downgrade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    url = f"sqlite:///{(tmp_path / 'legacy.sqlite3').as_posix()}"
    monkeypatch.setenv("TIP_DATABASE_URL", url)
    get_settings.cache_clear()
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    engine = create_engine(url)
    try:
        command.upgrade(config, "0001_create_users")
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO users (email, display_name) VALUES (:email, :name)"),
                {"email": "legacy@example.test", "name": "Legacy"},
            )
        command.upgrade(config, "head")
        with engine.connect() as conn:
            row = conn.execute(text("SELECT password_hash, role FROM users")).one()
            assert row.password_hash is None
            assert row.role == "user"
        command.check(config)
        command.downgrade(config, "0001_create_users")
        with engine.connect() as conn:
            email = conn.execute(text("SELECT email FROM users")).scalar_one()
            assert email == "legacy@example.test"
    finally:
        engine.dispose()
        get_settings.cache_clear()