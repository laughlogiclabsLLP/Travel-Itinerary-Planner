"""Authenticated account endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from app.api.v1.dependencies import get_current_user
from app.models import User

router = APIRouter(tags=["authentication"])


class CurrentUserOutput(BaseModel):
    """Only public account fields, never password hashes."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    display_name: str
    role: str


@router.get("/me", response_model=CurrentUserOutput)
def current_user(user: Annotated[User, Depends(get_current_user)]) -> User:
    """Return the authenticated user."""
    return user