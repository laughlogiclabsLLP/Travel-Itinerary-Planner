"""Unit tests for presence-only integration registry behavior."""

from pathlib import Path

import pytest

from app.integrations.registry import INTEGRATIONS, feature_statuses, require_integration

EXPECTED = {
    "google_login": ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"),
    "github_login": ("GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET"),
    "opentripmap": ("OPENTRIPMAP_API_KEY",),
    "email": ("RESEND_API_KEY", "EMAIL_FROM"),
    "object_storage": ("S3_ENDPOINT", "S3_BUCKET", "S3_ACCESS_KEY", "S3_SECRET_KEY"),
    "stripe": ("STRIPE_SECRET_KEY", "STRIPE_PUBLISHABLE_KEY", "STRIPE_WEBHOOK_SECRET"),
    "llm": ("LLM_API_KEY", "LLM_MODEL"),
    "sentry": ("SENTRY_DSN",),
}


@pytest.fixture(autouse=True)
def clear_integration_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("app.integrations.registry.PROJECT_ROOT", tmp_path)
    for variables in EXPECTED.values():
        for variable in variables:
            monkeypatch.delenv(variable, raising=False)


def test_registry_matches_reference() -> None:
    assert {name: item.required_env_vars for name, item in INTEGRATIONS.items()} == EXPECTED


@pytest.mark.parametrize("name", EXPECTED)
def test_each_required_variable_controls_readiness(
    name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    integration = INTEGRATIONS[name]
    assert not integration.is_enabled
    assert integration.reason == f"missing {', '.join(EXPECTED[name])}"
    for variable in EXPECTED[name]:
        monkeypatch.setenv(variable, "private-value")
    assert integration.is_enabled
    assert integration.reason is None
    for variable in EXPECTED[name]:
        monkeypatch.setenv(variable, "  ")
        assert not integration.is_enabled
        assert integration.reason == f"missing {variable}"
        monkeypatch.setenv(variable, "private-value")
    assert feature_statuses()[name] == {"enabled": True, "reason": None}


def test_unknown_integration_is_a_programming_error() -> None:
    with pytest.raises(KeyError):
        require_integration("not_registered")