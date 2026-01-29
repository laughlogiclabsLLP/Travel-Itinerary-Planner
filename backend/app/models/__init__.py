"""Application models registered for migration autogeneration."""

from app.models.refresh_token import RefreshToken
from app.models.trip import Trip
from app.models.user import User

__all__ = ["RefreshToken", "Trip", "User"]