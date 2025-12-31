"""Authentication and authorization integration tests."""

from collections.abc import Iterator
from typing import Annotated

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.v1.dependencies import require_role
from app.core.config import get_settings
from app.models import User
from app.services.authentication import access_token

SECRET = "test-only-authentication-secret-123456789"


@pytest.fixture(autouse=True)
def auth_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TIP_JWT_SECRET", SECRET)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_current_user_and_role(client: TestClient, db_session: Session) -> None:
    user = User(email="role@example.test", display_name="Role User", role="user")
    db_session.add(user)
    db_session.commit()
    token = access_token(user.id, SECRET)
    assert client.get("/api/v1/me").status_code == 401
    response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == {
        "id": user.id, "email": user.email, "display_name": user.display_name, "role": "user"
    }
    assert isinstance(client.app, FastAPI)

    @client.app.get("/test-admin")
    def admin(current: Annotated[User, Depends(require_role("admin"))]) -> dict[str, int]:
        return {"id": current.id}

    assert client.get("/test-admin", headers={"Authorization": f"Bearer {token}"}).status_code == (
        403
    )
    user.role = "admin"
    db_session.flush()
    assert client.get("/test-admin", headers={"Authorization": f"Bearer {token}"}).status_code == (
        200
    )


@pytest.mark.parametrize("token", ["invalid", jwt.encode({"sub": "1"}, SECRET, algorithm="HS256")])
def test_invalid_tokens_are_rejected(client: TestClient, token: str) -> None:
    response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"