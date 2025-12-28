"""Authentication rate limits and response security headers."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response

from app.core.config import get_settings
from app.main import create_app


@pytest.fixture(autouse=True)
def configured_secret(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TIP_JWT_SECRET", "test-only-authentication-secret-123456789")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_sixth_failed_login_is_limited(client: TestClient) -> None:
    payload = {"email": "missing@example.com", "password": "wrong"}
    responses = [client.post("/api/v1/auth/login", json=payload) for _ in range(6)]
    assert [response.status_code for response in responses] == [401] * 5 + [429]
    assert int(responses[-1].headers["retry-after"]) > 0


@pytest.mark.parametrize(
    ("route", "payload", "expected"),
    [
        ("register", {"email": "test@example.com", "display_name": "Test",
                      "password": "a long test password"}, 201),
        ("login", {"email": "missing@example.com", "password": "wrong"}, 401),
        ("refresh", None, 401),
        ("logout", None, 204),
    ],
)
def test_each_auth_route_is_limited(
    client: TestClient, route: str, payload: dict[str, str] | None, expected: int
) -> None:
    responses = [client.post(f"/api/v1/auth/{route}", json=payload) for _ in range(6)]
    assert [response.status_code for response in responses] == [expected] * 5 + [429]


def test_limits_are_independent_across_apps_and_routes(client: TestClient) -> None:
    for _ in range(5):
        assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.post("/api/v1/auth/logout").status_code == 429
    assert client.post("/api/v1/auth/refresh").status_code == 401
    with TestClient(create_app()) as another_client:
        assert another_client.post("/api/v1/auth/logout").status_code == 204
    assert all(client.get("/api/v1/health").status_code == 200 for _ in range(6))


def test_preflight_is_not_limited_and_429_retains_cors(client: TestClient) -> None:
    origin = "http://localhost:5173"
    preflight_headers = {"Origin": origin, "Access-Control-Request-Method": "POST"}
    for _ in range(6):
        assert client.options("/api/v1/auth/logout", headers=preflight_headers).status_code == 200
    for _ in range(5):
        assert client.post("/api/v1/auth/logout", headers={"Origin": origin}).status_code == 204
    response = client.post("/api/v1/auth/logout", headers={"Origin": origin})
    assert response.status_code == 429
    assert response.headers["access-control-allow-origin"] == origin


def assert_security_headers(response: Response) -> None:
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_security_headers_on_success_and_handled_errors(client: TestClient) -> None:
    responses = [
        client.get("/api/v1/health"),
        client.get("/api/v1/missing"),
        client.post("/api/v1/auth/login", json={}),
        client.post("/api/v1/auth/refresh"),
    ]
    for _ in range(5):
        limited = client.post("/api/v1/auth/refresh")
    responses.append(limited)
    assert [response.status_code for response in responses] == [200, 404, 422, 401, 429]
    for response in responses:
        assert_security_headers(response)
        assert "strict-transport-security" not in response.headers


def test_https_hsts_and_unhandled_error_headers() -> None:
    app: FastAPI = create_app()

    @app.get("/test-error")
    def fail() -> None:
        raise RuntimeError("test failure")

    with TestClient(app, base_url="https://testserver", raise_server_exceptions=False) as client:
        for path, status in [("/api/v1/health", 200), ("/test-error", 500)]:
            response = client.get(path)
            assert response.status_code == status
            assert_security_headers(response)
            assert response.headers["strict-transport-security"] == "max-age=31536000"