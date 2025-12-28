"""Reject signed tokens whose subjects cannot identify an existing user."""

import time

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings


@pytest.mark.parametrize("subject", ["0", "-1", "abc", "9223372036854775808", "99999"])
def test_invalid_or_unknown_subject(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, subject: str
) -> None:
    secret = "test-only-authentication-secret-123456789"
    monkeypatch.setenv("TIP_JWT_SECRET", secret)
    get_settings.cache_clear()
    now = int(time.time())
    token = jwt.encode({"sub": subject, "iat": now, "exp": now + 60}, secret, algorithm="HS256")
    try:
        response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
    finally:
        get_settings.cache_clear()