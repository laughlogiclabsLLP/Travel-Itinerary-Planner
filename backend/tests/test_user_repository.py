"""Repository-style checks and isolation guarantees for user fixtures."""

from collections.abc import Callable

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.models import User


def test_create_and_query_user(db_session: Session, make_user: Callable[..., User]) -> None:
    user = make_user(email="traveler@example.test", display_name="Traveler")
    db_session.commit()
    found = db_session.scalar(select(User).where(User.email == "traveler@example.test"))
    assert found is user
    assert found.id is not None
    assert found.created_at is not None


def test_unique_email_is_enforced(db_session: Session, make_user: Callable[..., User]) -> None:
    make_user(email="duplicate@example.test")
    with pytest.raises(IntegrityError):
        make_user(email="duplicate@example.test")
    db_session.rollback()


def test_database_starts_empty(db_session: Session, test_engine: Engine) -> None:
    assert test_engine.url.database in (None, "", ":memory:")
    assert db_session.scalar(select(func.count()).select_from(User)) == 0


def test_client_uses_isolated_database(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    def reject_development_engine() -> None:
        raise AssertionError("the production database dependency was used")

    monkeypatch.setattr("app.db.session.get_engine", reject_development_engine)
    assert isinstance(client.app, FastAPI)

    @client.app.get("/test-isolated-session")
    def session_check(session: Session = Depends(get_session)) -> dict[str, bool]:
        return {"isolated": session is db_session}

    response = client.get("/test-isolated-session")
    assert response.status_code == 200
    assert response.json() == {"isolated": True}