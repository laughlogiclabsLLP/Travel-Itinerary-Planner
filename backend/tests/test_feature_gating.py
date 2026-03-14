"""Integration tests for feature discovery and provider gating."""

from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.integrations.registry import INTEGRATIONS, require_integration
from app.main import create_app


@pytest.fixture(autouse=True)
def clear_integration_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("app.integrations.registry.PROJECT_ROOT", tmp_path)
    for integration in INTEGRATIONS.values():
        for variable in integration.required_env_vars:
            monkeypatch.delenv(variable, raising=False)


def test_discovery_is_public_dynamic_and_never_exposes_values(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    response = client.get("/api/v1/config/features")
    assert response.status_code == 200
    assert set(response.json()) == {
        "google_login", "github_login", "opentripmap", "email",
        "object_storage", "stripe", "llm", "sentry",
    }
    assert response.json()["google_login"] == {
        "enabled": False,
        "reason": "missing GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET",
    }
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "secret-marker-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "secret-marker-password")
    response = client.get("/api/v1/config/features", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 200
    assert response.json()["google_login"] == {"enabled": True, "reason": None}
    assert "secret-marker" not in response.text
    monkeypatch.delenv("GOOGLE_CLIENT_SECRET")
    response = client.get("/api/v1/config/features")
    assert response.json()["google_login"] == {
        "enabled": False,
        "reason": "missing GOOGLE_CLIENT_SECRET",
    }
    assert "secret-marker" not in response.text


@pytest.mark.parametrize(
    ("name", "client_id", "client_secret"),
    [
        ("google_login", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"),
        ("github_login", "GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET"),
    ],
)
def test_oauth_discovery_requires_both_credentials_without_disclosure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    client_id: str,
    client_secret: str,
) -> None:
    response = client.get("/api/v1/config/features")
    assert response.json()[name] == {
        "enabled": False,
        "reason": f"missing {client_id}, {client_secret}",
    }
    monkeypatch.setenv(client_id, "fake-id-marker")
    response = client.get("/api/v1/config/features")
    assert response.json()[name] == {"enabled": False, "reason": f"missing {client_secret}"}
    monkeypatch.setenv(client_secret, "fake-secret-marker")
    response = client.get("/api/v1/config/features")
    assert response.json()[name] == {"enabled": True, "reason": None}
    assert "fake-id-marker" not in response.text
    assert "fake-secret-marker" not in response.text
    monkeypatch.setenv(client_id, " ")
    response = client.get("/api/v1/config/features")
    assert response.json()[name] == {"enabled": False, "reason": f"missing {client_id}"}
    assert "fake-secret-marker" not in response.text


@pytest.fixture(name="gated_client")
def make_gated_client() -> Iterator[tuple[TestClient, Mock]]:
    app = create_app()
    provider = Mock(return_value={"result": "mocked"})

    @app.get("/test-provider")
    def gated_route() -> dict[str, str]:
        require_integration("google_login")
        result: dict[str, str] = provider()
        return result

    with TestClient(app) as client:
        yield client, provider


def test_disabled_provider_returns_safe_503_without_calling_provider(
    gated_client: tuple[TestClient, Mock], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, provider = gated_client
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "secret-marker-id")
    response = client.get("/test-provider")
    assert response.status_code == 503
    assert response.json() == {
        "error": {"code": "FEATURE_NOT_CONFIGURED", "message": "Feature not configured"}
    }
    assert "secret-marker" not in response.text
    provider.assert_not_called()


def test_enabled_provider_is_called(
    gated_client: tuple[TestClient, Mock], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, provider = gated_client
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "private-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "private-secret")
    response = client.get("/test-provider")
    assert response.status_code == 200
    assert response.json() == {"result": "mocked"}
    provider.assert_called_once_with()