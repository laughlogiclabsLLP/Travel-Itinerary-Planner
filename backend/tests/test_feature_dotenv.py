"""Tests for integration dotenv fallback and environment precedence."""

from pathlib import Path

import pytest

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