"""Public registration behavior and validation checks."""

from unittest.mock import MagicMock

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.registration import RegistrationInput
from app.services.registration import register_user


def test_registration_creates_user_without_returning_hash(
    client: TestClient, db_session: Session
) -> None:
    password = "A safe passphrase 123"
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "Person@example.com", "display_name": "Person", "password": password},
    )
    assert response.status_code == 201
    assert "hash" not in response.text.lower()
    assert password not in response.text
    user = db_session.scalar(select(User).where(User.email == "person@example.com"))
    assert user is not None and user.password_hash is not None
    assert user.role == "user"
    assert PasswordHasher().verify(user.password_hash, password)


def test_duplicate_registration_returns_same_response(
    client: TestClient, db_session: Session
) -> None:
    payload = {
        "email": "user@example.com", "display_name": "First", "password": "Long passphrase 123"
    }
    first = client.post("/api/v1/auth/register", json=payload)
    user = db_session.scalar(select(User).where(User.email == "user@example.com"))
    assert user is not None
    original_hash = user.password_hash
    duplicate = client.post(
        "/api/v1/auth/register",
        json={**payload, "email": "USER@example.com", "display_name": "Other"},
    )
    assert first.status_code == duplicate.status_code == 201
    assert first.json() == duplicate.json()
    db_session.refresh(user)
    assert user.display_name == "First" and user.password_hash == original_hash
    assert len(db_session.scalars(select(User)).all()) == 1


def test_registration_rejects_bad_input_without_echoing_password(client: TestClient) -> None:
    base = {"email": "user@example.com", "display_name": "User", "password": "short"}
    response = client.post("/api/v1/auth/register", json=base)
    assert response.status_code == 422 and "short" not in response.text
    assert client.post(
        "/api/v1/auth/register", json={**base, "password": "long enough password", "role": "admin"}
    ).status_code == 422
    assert client.post(
        "/api/v1/auth/register", json={**base, "password": " " * 12}
    ).status_code == 422


def test_registration_race_and_other_database_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.registration.hash_password", lambda _: "hash")
    payload = RegistrationInput(
        email="race@example.com", display_name="Race", password="long enough password"
    )
    session = MagicMock(spec=Session)
    session.scalar.side_effect = [None, 42]
    session.commit.side_effect = IntegrityError("insert", {}, Exception("duplicate"))
    register_user(session, payload)
    session.rollback.assert_called_once()

    session = MagicMock(spec=Session)
    session.scalar.side_effect = [None, None]
    session.commit.side_effect = IntegrityError("insert", {}, Exception("other constraint"))
    with pytest.raises(IntegrityError):
        register_user(session, payload)
    session.rollback.assert_called_once()