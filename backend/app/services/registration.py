"""Create an account without disclosing whether an email already exists."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import User
from app.schemas.registration import RegistrationInput


def register_user(session: Session, payload: RegistrationInput) -> None:
    """Hash the password and create a user unless that email is already in use."""
    email = str(payload.email).casefold()
    password_hash = hash_password(payload.password)

    def exists() -> bool:
        return session.scalar(select(User.id).where(func.lower(User.email) == email)) is not None

    if exists():
        return
    session.add(User(email=email, display_name=payload.display_name, password_hash=password_hash))
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        if not exists():
            raise