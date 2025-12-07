"""Database model and Alembic migration integration tests."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_engine, get_session
from app.models import User


@pytest.fixture
def migrated_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[str, Config]]:
    """Use a disposable on-disk database, never the developer database."""
    database_url = f"sqlite:///{(tmp_path / 'test.sqlite3').as_posix()}"
    monkeypatch.setenv("TIP_DATABASE_URL", database_url)
    get_settings.cache_clear()
    get_engine.cache_clear()
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    try:
        yield database_url, config
    finally:
        get_engine().dispose()
        get_engine.cache_clear()
        get_settings.cache_clear()


def test_upgrade_user_constraints_and_downgrade(migrated_database: tuple[str, Config]) -> None:
    url, config = migrated_database
    engine = create_engine(url)
    try:
        inspector = inspect(engine)
        assert "users" in inspector.get_table_names()
        assert {column["name"] for column in inspector.get_columns("users")} == {
            "id", "email", "display_name", "created_at"
        }
        assert any(
            constraint["column_names"] == ["email"]
            for constraint in inspector.get_unique_constraints("users")
        )
        with Session(engine) as session:
            user = User(email="one@example.com", display_name="One")
            session.add(user)
            session.commit()
            assert user.id is not None
            assert user.created_at is not None
            session.add(User(email="one@example.com", display_name="Duplicate"))
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()
        command.check(config)
        command.downgrade(config, "base")
        assert "users" not in inspect(engine).get_table_names()
    finally:
        engine.dispose()


def test_session_dependency_closes(migrated_database: tuple[str, Config]) -> None:
    iterator = get_session()
    session = next(iterator)
    session.add(User(email="uncommitted@example.com", display_name="Uncommitted"))
    session.flush()
    iterator.close()
    with Session(get_engine()) as check:
        assert check.query(User).count() == 0