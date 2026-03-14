"""Tests for integration dotenv fallback and environment precedence."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.integrations.registry import INTEGRATIONS


@pytest.fixture(autouse=True)
def clear_integration_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("app.integrations.registry.PROJECT_ROOT", tmp_path)
    for integration in INTEGRATIONS.values():
        for variable in integration.required_env_vars:
            monkeypatch.delenv(variable, raising=False)


def test_dotenv_fallback_and_environment_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / ".env").write_text(
        "GOOGLE_CLIENT_ID=private-file-id\nGOOGLE_CLIENT_SECRET=private-file-secret\n",
        encoding="utf-8",
    )
    assert INTEGRATIONS["google_login"].is_enabled
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "")
    assert INTEGRATIONS["google_login"].reason == "missing GOOGLE_CLIENT_SECRET"


@pytest.mark.parametrize(
    ("name", "client_id", "client_secret"),
    [
        ("google_login", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"),
        ("github_login", "GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET"),
    ],
)
def test_oauth_dotenv_discovery_respects_blank_overrides_and_hides_values(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    name: str,
    client_id: str,
    client_secret: str,
) -> None:
    (tmp_path / ".env").write_text(
        f"{client_id}=file-id-marker\n{client_secret}=file-secret-marker\n",
        encoding="utf-8",
    )
    response = client.get("/api/v1/config/features")
    assert response.json()[name] == {"enabled": True, "reason": None}
    assert "file-id-marker" not in response.text
    assert "file-secret-marker" not in response.text

    monkeypatch.setenv(client_secret, "  ")
    response = client.get("/api/v1/config/features")
    assert response.json()[name] == {"enabled": False, "reason": f"missing {client_secret}"}
    assert "file-id-marker" not in response.text
    assert "file-secret-marker" not in response.text

    monkeypatch.delenv(client_secret)
    response = client.get("/api/v1/config/features")
    assert response.json()[name] == {"enabled": True, "reason": None}
    assert "file-id-marker" not in response.text
    assert "file-secret-marker" not in response.text