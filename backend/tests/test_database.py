"""Database model and Alembic migration integration tests."""

import os
import shutil
import subprocess
import sys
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


def test_alembic_cli_and_autogenerate_in_isolated_directory(tmp_path: Path) -> None:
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
    env = os.environ.copy()
    env["TIP_DATABASE_URL"] = f"sqlite:///{(tmp_path / 'cli.sqlite3').as_posix()}"

    def run_alembic(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "alembic", "-c", str(config), *args],
            cwd=backend,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )

    run_alembic("upgrade", "head")
    run_alembic("check")
    run_alembic("revision", "--autogenerate", "-m", "verify template")
    revisions = list((migrations / "versions").glob("*.py"))
    assert len(revisions) == 2
    assert any("verify template" in path.read_text(encoding="utf-8") for path in revisions)
    run_alembic("upgrade", "head")
    run_alembic("downgrade", "base")
    engine = create_engine(env["TIP_DATABASE_URL"])
    try:
        assert "users" not in inspect(engine).get_table_names()
    finally:
        engine.dispose()