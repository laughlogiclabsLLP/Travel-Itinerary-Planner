"""Independent safety checks for the E2E reset endpoint."""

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
def test_environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TIP_ENV", "test")
    monkeypatch.setenv("TIP_DATABASE_URL", "sqlite://")
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_engine().dispose()
    get_engine.cache_clear()
    get_settings.cache_clear()


@pytest.mark.usefixtures("test_environment")
def test_mismatched_cached_engine_cannot_be_reset(monkeypatch: pytest.MonkeyPatch) -> None:
    with TestClient(create_app()) as client:
        assert client.post("/api/v1/testing/reset").status_code == 204
        with Session(get_engine()) as session:
            session.add(User(email="preserved@example.test", display_name="Preserved"))
            session.commit()
        monkeypatch.setenv("TIP_DATABASE_URL", "sqlite:///:memory:")
        get_settings.cache_clear()
        assert client.post("/api/v1/testing/reset").status_code == 404
        with Session(get_engine()) as session:
            assert session.scalar(select(User).where(User.email == "preserved@example.test"))


@pytest.mark.usefixtures("test_environment")
def test_reset_can_be_repeated_and_recreates_usable_schema() -> None:
    with TestClient(create_app()) as client:
        assert client.post("/api/v1/testing/reset").status_code == 204
        with Session(get_engine()) as session:
            session.add(User(email="removed@example.test", display_name="Removed"))
            session.commit()
        assert client.post("/api/v1/testing/reset").status_code == 204
        with Session(get_engine()) as session:
            assert session.scalar(select(User).where(User.email == "removed@example.test")) is None
            session.add(User(email="new@example.test", display_name="New"))
            session.commit()
            assert session.scalar(select(User).where(User.email == "new@example.test")) is not None


@pytest.mark.usefixtures("test_environment")
def test_reset_is_hidden_from_openapi_even_when_available() -> None:
    with TestClient(create_app()) as client:
        assert client.post("/api/v1/testing/reset").status_code == 204
        assert "/api/v1/testing/reset" not in client.get("/api/v1/openapi.json").json()["paths"]


@pytest.mark.usefixtures("test_environment")
def test_persistent_database_is_never_reset(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    database_url = f"sqlite:///{(tmp_path / 'data.db').as_posix()}"
    monkeypatch.setenv("TIP_DATABASE_URL", database_url)
    get_settings.cache_clear()
    get_engine.cache_clear()
    from app.db.base import Base

    Base.metadata.create_all(get_engine())
    with Session(get_engine()) as session:
        session.add(User(email="persistent@example.test", display_name="Persistent"))
        session.commit()
    with TestClient(create_app()) as client:
        assert client.post("/api/v1/testing/reset").status_code == 404
    with Session(get_engine()) as session:
        assert session.scalar(select(User).where(User.email == "persistent@example.test"))


@pytest.mark.usefixtures("test_environment")
@pytest.mark.parametrize(
    "database_url", ["sqlite:///?cache=shared", "sqlite:///file:shared?mode=memory&uri=true"]
)
def test_sqlite_query_parameters_are_rejected(
    monkeypatch: pytest.MonkeyPatch, database_url: str
) -> None:
    monkeypatch.setenv("TIP_DATABASE_URL", database_url)
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        assert client.post("/api/v1/testing/reset").status_code == 404


@pytest.mark.usefixtures("test_environment")
@pytest.mark.parametrize("environment", ["development", "production"])
def test_reset_is_not_registered_outside_test_mode(
    monkeypatch: pytest.MonkeyPatch, environment: str
) -> None:
    monkeypatch.setenv("TIP_ENV", environment)
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        assert client.post("/api/v1/testing/reset").status_code == 404
        assert "/api/v1/testing/reset" not in client.get("/api/v1/openapi.json").json()["paths"]