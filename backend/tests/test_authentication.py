"""Integration checks for login, refresh rotation, replay, and logout."""

import time
from collections.abc import Iterator

import jwt
import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import RefreshToken, User

TEST_SECRET = "test-only-secret-that-is-long-enough-123"
PASSWORD = "a valid test password"
COOKIE = "tip_refresh"


@pytest.fixture(autouse=True)
def configured_secret(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TIP_JWT_SECRET", TEST_SECRET)
    monkeypatch.setenv("TIP_REFRESH_COOKIE_SECURE", "false")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def login(client: TestClient) -> Response:
    return client.post(
        "/api/v1/auth/login", json={"email": "person@example.com", "password": PASSWORD}
    )


def add_user(session: Session) -> User:
    user = User(
        email="person@example.com",
        display_name="Person",
        password_hash=PasswordHasher().hash(PASSWORD),
    )
    session.add(user)
    session.commit()
    return user


def test_login_refresh_and_reuse_revokes_family(client: TestClient, db_session: Session) -> None:
    user = add_user(db_session)
    response = login(client)
    assert response.status_code == 200
    decoded = jwt.decode(response.json()["access_token"], TEST_SECRET, algorithms=["HS256"])
    assert decoded["sub"] == str(user.id)
    assert decoded["exp"] - decoded["iat"] == 900
    cookie_header = response.headers["set-cookie"].lower()
    assert "httponly" in cookie_header and "samesite=strict" in cookie_header
    assert "path=/api/v1/auth" in cookie_header
    assert response.headers["cache-control"] == "no-store"
    old = client.cookies.get(COOKIE)
    assert old
    assert all(row.token_hash != old for row in db_session.scalars(select(RefreshToken)))
    rotated = client.post("/api/v1/auth/refresh")
    assert rotated.status_code == 200
    new = client.cookies.get(COOKIE)
    assert new and new != old
    client.cookies.set(COOKIE, old, path="/api/v1/auth")
    assert client.post("/api/v1/auth/refresh").status_code == 401
    client.cookies.set(COOKIE, new, path="/api/v1/auth")
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_invalid_credentials_logout_and_expired_refresh(
    client: TestClient, db_session: Session
) -> None:
    user = add_user(db_session)
    wrong = client.post("/api/v1/auth/login", json={"email": user.email, "password": "wrong"})
    missing = client.post(
        "/api/v1/auth/login", json={"email": "missing@example.com", "password": "wrong"}
    )
    assert wrong.status_code == missing.status_code == 401
    assert wrong.json() == missing.json()
    assert login(client).status_code == 200
    raw = client.cookies.get(COOKIE)
    token = db_session.scalar(select(RefreshToken))
    assert token is not None
    token.expires_at = int(time.time()) - 1
    db_session.commit()
    assert client.post("/api/v1/auth/refresh").status_code == 401
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert not client.cookies.get(COOKIE)
    client.cookies.set(COOKIE, raw, path="/api/v1/auth")
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_missing_secret_fails_closed(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TIP_JWT_SECRET", raising=False)
    get_settings.cache_clear()
    assert login(client).status_code == 503
    assert client.post("/api/v1/auth/refresh").status_code == 503


def test_logout_revokes_active_family_and_clears_cookie(
    client: TestClient, db_session: Session
) -> None:
    add_user(db_session)
    assert login(client).status_code == 200
    raw = client.cookies.get(COOKIE)
    assert raw
    response = client.post("/api/v1/auth/logout")
    assert response.status_code == 204
    assert response.headers["cache-control"] == "no-store"
    assert not client.cookies.get(COOKIE)
    client.cookies.set(COOKIE, raw, path="/api/v1/auth")
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_replay_does_not_revoke_another_login_family(
    client: TestClient, db_session: Session
) -> None:
    add_user(db_session)
    assert login(client).status_code == 200
    first = client.cookies.get(COOKIE)
    assert first
    assert client.post("/api/v1/auth/refresh").status_code == 200
    assert login(client).status_code == 200
    other_family = client.cookies.get(COOKIE)
    assert other_family
    client.cookies.set(COOKIE, first, path="/api/v1/auth")
    assert client.post("/api/v1/auth/refresh").status_code == 401
    client.cookies.set(COOKIE, other_family, path="/api/v1/auth")
    assert client.post("/api/v1/auth/refresh").status_code == 200


def test_legacy_user_cannot_log_in_and_secure_cookie_is_default(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = User(email="person@example.com", display_name="Legacy", password_hash=None)
    db_session.add(user)
    db_session.commit()
    assert login(client).status_code == 401
    user.password_hash = PasswordHasher().hash(PASSWORD)
    db_session.commit()
    monkeypatch.delenv("TIP_REFRESH_COOKIE_SECURE", raising=False)
    get_settings.cache_clear()
    response = login(client)
    assert response.status_code == 200
    assert "secure" in response.headers["set-cookie"].lower()


def test_refresh_without_cookie_and_unknown_logout(client: TestClient) -> None:
    assert client.post("/api/v1/auth/refresh").status_code == 401
    assert client.post("/api/v1/auth/logout").status_code == 204