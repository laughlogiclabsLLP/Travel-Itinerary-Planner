"""Presence-only configuration checks for key-gated integrations."""

import os
from dataclasses import dataclass

from dotenv import dotenv_values

from app.core.config import PROJECT_ROOT


@dataclass(frozen=True)
class Integration:
    """A public feature name and the environment variable names it requires."""

    name: str
    required_env_vars: tuple[str, ...]

    @property
    def missing_env_vars(self) -> tuple[str, ...]:
        """Return missing or blank variable names, never their values."""
        file_values = dotenv_values(PROJECT_ROOT / ".env", interpolate=False)
        return tuple(
            name
            for name in self.required_env_vars
            if not (os.environ.get(name, file_values.get(name)) or "").strip()
        )

    @property
    def is_enabled(self) -> bool:
        return not self.missing_env_vars

    @property
    def reason(self) -> str | None:
        missing = self.missing_env_vars
        return f"missing {', '.join(missing)}" if missing else None


INTEGRATIONS: dict[str, Integration] = {
    integration.name: integration
    for integration in (
        Integration("google_login", ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET")),
        Integration("github_login", ("GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET")),
        Integration("opentripmap", ("OPENTRIPMAP_API_KEY",)),
        Integration("email", ("RESEND_API_KEY", "EMAIL_FROM")),
        Integration(
            "object_storage", ("S3_ENDPOINT", "S3_BUCKET", "S3_ACCESS_KEY", "S3_SECRET_KEY")
        ),
        Integration(
            "stripe", ("STRIPE_SECRET_KEY", "STRIPE_PUBLISHABLE_KEY", "STRIPE_WEBHOOK_SECRET")
        ),
        Integration("llm", ("LLM_API_KEY", "LLM_MODEL")),
        Integration("sentry", ("SENTRY_DSN",)),
    )
}


class FeatureNotConfiguredError(Exception):
    """A requested feature is unavailable because its configuration is missing."""


def require_integration(name: str) -> None:
    """Reject an unconfigured integration before invoking its provider.

    Unknown names raise KeyError as programmer errors rather than silently disabling a typo.
    """
    if not INTEGRATIONS[name].is_enabled:
        raise FeatureNotConfiguredError


def feature_statuses() -> dict[str, dict[str, bool | str | None]]:
    """Return only readiness and missing variable names for public discovery."""
    statuses: dict[str, dict[str, bool | str | None]] = {}
    for name, integration in INTEGRATIONS.items():
        missing = integration.missing_env_vars
        statuses[name] = {
            "enabled": not missing,
            "reason": f"missing {', '.join(missing)}" if missing else None,
        }
    return statuses