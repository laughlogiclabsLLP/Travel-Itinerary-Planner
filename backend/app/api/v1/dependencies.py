"""Bearer authentication and role authorization dependencies."""

from collections.abc import Callable
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_session
from app.models import User

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    session: Annotated[Session, Depends(get_session)],
    request: Request,
) -> User:
    """Verify a short-lived access token and load its current user."""
    unauthorized = HTTPException(status_code=401, headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise unauthorized
    settings = getattr(request.app.state, "auth_settings", None) or get_settings()
    secret = settings.jwt_secret.get_secret_value() if settings.jwt_secret else ""
    if len(secret) < 32:
        raise HTTPException(status_code=503)
    try:
        payload = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=["HS256"],
            options={"require": ["sub", "iat", "exp"]},
        )
        subject = payload["sub"]
        if not isinstance(subject, str) or not subject.isascii() or not subject.isdecimal():
            raise unauthorized
        user_id = int(subject)
        if user_id <= 0 or user_id > 2**63 - 1:
            raise unauthorized
    except (InvalidTokenError, ValueError, OverflowError) as exc:
        raise unauthorized from exc
    user = session.get(User, user_id)
    if user is None:
        raise unauthorized
    return user


def require_role(role: str) -> Callable[..., User]:
    """Require an authenticated user to have the specified role."""

    def authorize(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role != role:
            raise HTTPException(status_code=403)
        return user

    return authorize