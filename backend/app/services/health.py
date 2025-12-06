"""Health status service."""


def get_health_status(version: str) -> dict[str, str]:
    """Return the current API health information."""
    return {"status": "ok", "version": version}
