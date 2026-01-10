"""Public integration configuration discovery."""

from fastapi import APIRouter

from app.integrations.registry import feature_statuses

router = APIRouter()


@router.get("/config/features")
def features() -> dict[str, dict[str, bool | str | None]]:
    """Expose readiness without exposing configuration values."""
    return feature_statuses()