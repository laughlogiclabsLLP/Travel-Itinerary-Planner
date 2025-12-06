"""Public health endpoint."""

from fastapi import APIRouter, Request

from app.services.health import get_health_status

router = APIRouter()


@router.get("/health")
def health(request: Request) -> dict[str, str]:
    """Return API health and configured version information."""
    version: str = request.app.version
    return get_health_status(version)