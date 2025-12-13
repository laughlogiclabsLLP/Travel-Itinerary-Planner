"""Isolated in-memory database, session, API client, and user factory fixtures."""

from collections.abc import Callable, Iterator
from itertools import count

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_session
from app.main import create_app
from app.models import User


@pytest.fixture(scope="session")
def test_engine() -> Iterator[Engine]:
    """Use a shared in-memory SQLite connection rather than a development database."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine: Engine) -> Iterator[Session]:
    """Roll back each test, including application commits made through savepoints."""
    with test_engine.connect() as connection:
        connection.exec_driver_sql("BEGIN")
        transaction = connection.get_transaction()
        assert transaction is not None
        with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
            try:
                yield session
            finally:
                session.close()
                transaction.rollback()


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    """Override the API's database dependency with the isolated test session."""
    app = create_app()
    app.dependency_overrides[get_session] = lambda: db_session
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def make_user(db_session: Session) -> Callable[..., User]:
    """Build and flush a user, allowing tests to override its fields."""
    sequence = count(1)

    def factory(*, email: str | None = None, display_name: str = "Test User") -> User:
        user = User(email=email or f"user{next(sequence)}@example.test", display_name=display_name)
        db_session.add(user)
        db_session.flush()
        return user

    return factory
