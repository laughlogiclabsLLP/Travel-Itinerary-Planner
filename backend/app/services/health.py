"""Health status service."""


def get_health_status() -> dict[str, str]:
    """Return the current API health information."""
    return {"status": "ok", "version": "0.1.0"}
