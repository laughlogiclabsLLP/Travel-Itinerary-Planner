"""Public registration endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.schemas.registration import RegistrationInput, RegistrationOutput
from app.services.registration import register_user

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=RegistrationOutput, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegistrationInput, session: Annotated[Session, Depends(get_session)]
) -> RegistrationOutput:
    """Accept a registration request without confirming account existence."""
    register_user(session, payload)
    return RegistrationOutput()