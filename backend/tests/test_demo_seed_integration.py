"""Exercise the seeded account through the API and command transaction."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import seed
from app.core.config import get_settings
from app.db.base import Base
from app.models import Trip, User
from app.services.demo_seed import DEMO_EMAIL, DEMO_PASSWORD, seed_demo


def test_demo_login_and_itinerary(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TIP_JWT_SECRET", "test-only-secret-that-is-long-enough-123")
    get_settings.cache_clear()
    try:
        assert seed_demo(db_session)
        login = client.post(
            "/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD}
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        trip = db_session.scalar(select(Trip))
        assert trip is not None
        response = client.get(f"/api/v1/trips/{trip.id}/itinerary", headers=headers)
        assert response.status_code == 200
        days = response.json()["days"]
        assert len(days) == 5
        assert all(len(day["activities"]) == 1 for day in days)
    finally:
        get_settings.cache_clear()


def test_command_rolls_back_partial_seed(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(seed, "get_settings", lambda: SimpleNamespace(database_url="test"))
    monkeypatch.setattr(seed, "require_local_demo_database", lambda url: None)
    monkeypatch.setattr(seed, "get_engine", lambda: engine)

    def fail_after_write(session: Session) -> bool:
        session.add(User(email="partial@example.com", display_name="Partial"))
        session.flush()
        raise SQLAlchemyError("simulated failure")

    monkeypatch.setattr(seed, "seed_demo", fail_after_write)
    try:
        assert seed.main() == 1
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(User)) == 0
    finally:
        engine.dispose()