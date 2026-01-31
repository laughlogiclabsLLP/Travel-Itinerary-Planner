"""Shared data and fixtures for the trip API integration tests."""

from collections.abc import Callable, Iterator
from typing import Any

import pytest

from app.core.config import get_settings
from app.models import User
from app.services.authentication import access_token

SECRET = "test-only-authentication-secret-123456789"
URL = "/api/v1/trips"
TRIP: dict[str, Any] = {
    "title": "Paris", "destination": "France", "start_date": "2027-05-01",
    "end_date": "2027-05-03", "currency": "EUR",
}


@pytest.fixture(autouse=True)
def auth_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TIP_JWT_SECRET", SECRET)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def users(make_user: Callable[..., User]) -> tuple[dict[str, str], dict[str, str]]:
    def headers(user: User) -> dict[str, str]:
        return {"Authorization": f"Bearer {access_token(user.id, SECRET)}"}
    return headers(make_user()), headers(make_user())