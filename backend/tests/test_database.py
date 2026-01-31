"""Database model and Alembic migration integration tests."""

import shutil
from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.config import main as alembic_main
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_engine, get_session
from app.models import Trip, User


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
            "id", "email", "display_name", "created_at", "password_hash", "role"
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


def test_trip_schema_and_persistence(migrated_database: tuple[str, Config]) -> None:
    url, config = migrated_database
    engine = create_engine(url)
    try:
        inspector = inspect(engine)
        columns = {column["name"]: column for column in inspector.get_columns("trips")}
        assert set(columns) == {
            "id", "owner_id", "title", "destination", "start_date", "end_date",
            "currency", "status", "cover_url", "created_at", "updated_at",
        }
        assert columns["cover_url"]["nullable"]
        assert all(
            not column["nullable"] for name, column in columns.items() if name != "cover_url"
        )
        assert {tuple(index["column_names"]) for index in inspector.get_indexes("trips")} == {
            ("owner_id",), ("start_date",), ("end_date",),
        }
        fk = inspector.get_foreign_keys("trips")
        assert len(fk) == 1
        assert fk[0]["constrained_columns"] == ["owner_id"]
        assert fk[0]["referred_table"] == "users"
        assert fk[0]["referred_columns"] == ["id"]
        with Session(engine) as session:
            session.execute(text("PRAGMA foreign_keys=ON"))
            user = User(email="traveler@example.test", display_name="Traveler")
            session.add(user)
            session.flush()
            trip = Trip(owner_id=user.id, title="Trip", destination="Paris",
                        start_date=date(2027, 3, 1), end_date=date(2027, 3, 5), currency="EUR")
            session.add(trip)
            session.commit()
            assert (trip.owner_id, trip.start_date, trip.end_date, trip.currency) == (
                user.id, date(2027, 3, 1), date(2027, 3, 5), "EUR"
            )
            assert trip.status == "draft" and trip.cover_url is None
            assert trip.created_at is not None and trip.updated_at is not None
            trip.updated_at = datetime(2000, 1, 1)
            trip.status = "planned"
            trip.cover_url = "https://example.test/cover.jpg"
            session.commit()
            trip.title = "Updated trip"
            session.commit()
            assert trip.updated_at > datetime(2000, 1, 1)
            assert trip.status == "planned" and trip.cover_url == "https://example.test/cover.jpg"
            session.add(Trip(owner_id=999999, title="Invalid", destination="Paris",
                             start_date=date(2027, 3, 1), end_date=date(2027, 3, 5),
                             currency="EUR", status="planned"))
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()
        command.check(config)
    finally:
        engine.dispose()


def test_trip_migration_round_trip(migrated_database: tuple[str, Config]) -> None:
    url, config = migrated_database
    engine = create_engine(url)
    try:
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO users (email, display_name) VALUES ('keep@test', 'Keep')")
            )
        command.downgrade(config, "0003_refresh_tokens")
        assert "trips" not in inspect(engine).get_table_names()
        with engine.connect() as conn:
            assert conn.execute(text("SELECT email FROM users")).scalar_one() == "keep@test"
        command.upgrade(config, "head")
        assert "trips" in inspect(engine).get_table_names()
        command.check(config)
    finally:
        engine.dispose()


def test_alembic_cli_and_autogenerate_in_isolated_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Exercise documented commands without modifying tracked migrations or the dev database."""
    backend = Path(__file__).resolve().parents[1]
    migrations = tmp_path / "migrations"
    shutil.copytree(
        backend / "migrations", migrations, ignore=shutil.ignore_patterns("__pycache__")
    )
    config = tmp_path / "alembic.ini"
    config.write_text(
        f"[alembic]\nscript_location = {migrations.as_posix()}\n"
        f"prepend_sys_path = {backend.as_posix()}\npath_separator = os\n",
        encoding="utf-8",
    )
    url = f"sqlite:///{(tmp_path / 'cli.sqlite3').as_posix()}"
    monkeypatch.setenv("TIP_DATABASE_URL", url)
    get_settings.cache_clear()

    # Exercise Alembic's actual CLI parser without repeated process startup.
    commands = [
        ["upgrade", "head"],
        ["check"],
        ["revision", "--autogenerate", "-m", "verify template"],
        ["upgrade", "head"],
        ["downgrade", "base"],
    ]
    try:
        for args in commands:
            alembic_main(argv=["-c", str(config), *args])
    finally:
        get_settings.cache_clear()
    revisions = list((migrations / "versions").glob("*.py"))
    assert len(revisions) == 5
    assert any("verify template" in path.read_text(encoding="utf-8") for path in revisions)
    engine = create_engine(url)
    try:
        assert "users" not in inspect(engine).get_table_names()
    finally:
        engine.dispose()