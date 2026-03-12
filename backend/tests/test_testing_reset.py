"""Safety and isolation checks for the E2E-only database reset."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_engine
from app.main import create_app
from app.models import User


@pytest.fixture
def isolated_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TIP_ENV", "test")
    monkeypatch.setenv("TIP_DATABASE_URL", "sqlite://")
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_engine().dispose()
    get_engine.cache_clear()
    get_settings.cache_clear()


@pytest.mark.usefixtures("isolated_settings")
def test_reset_is_restricted_to_in_memory_test_database(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    with TestClient(create_app()) as client:
        assert client.post("/api/v1/testing/reset").status_code == 204
        with Session(get_engine()) as session:
            session.add(User(email="reset@example.test", display_name="Reset"))
            session.commit()
        assert client.post("/api/v1/testing/reset").status_code == 204
        with Session(get_engine()) as session:
            assert session.scalars(select(User)).all() == []

        monkeypatch.setenv("TIP_DATABASE_URL", f"sqlite:///{tmp_path}/persistent.sqlite3")
        get_settings.cache_clear()
        assert client.post("/api/v1/testing/reset").status_code == 404
        monkeypatch.setenv("TIP_ENV", "production")
        get_settings.cache_clear()
        assert client.post("/api/v1/testing/reset").status_code == 404
    assert TestClient(create_app()).post("/api/v1/testing/reset").status_code == 404