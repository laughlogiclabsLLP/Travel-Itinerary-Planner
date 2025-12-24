"""Login and refresh-cookie endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_session
from app.schemas.authentication import AccessTokenOutput, LoginInput
from app.services.authentication import (
    REFRESH_SECONDS,
    access_token,
    authenticate,
    logout_family,
    rotate,
    start_session,
)

router = APIRouter(prefix="/auth", tags=["authentication"])
COOKIE_NAME = "tip_refresh"
COOKIE_PATH = "/api/v1/auth"


def _signing_secret() -> str:
    configured = get_settings().jwt_secret
    secret = configured.get_secret_value() if configured else ""
    if len(secret) < 32:
        raise HTTPException(status_code=503)
    return secret


def _set_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=REFRESH_SECONDS,
        httponly=True,
        secure=get_settings().refresh_cookie_secure,
        samesite="strict",
        path=COOKIE_PATH,
    )
    response.headers["Cache-Control"] = "no-store"


@router.post("/login", response_model=AccessTokenOutput)
def login(
    payload: LoginInput, response: Response, session: Annotated[Session, Depends(get_session)]
) -> AccessTokenOutput:
    """Authenticate and create an independent refresh family."""
    secret = _signing_secret()
    user = authenticate(session, str(payload.email), payload.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    _set_cookie(response, start_session(session, user.id))
    return AccessTokenOutput(access_token=access_token(user.id, secret))


@router.post("/refresh", response_model=AccessTokenOutput)
def refresh(
    request: Request, response: Response, session: Annotated[Session, Depends(get_session)]
) -> AccessTokenOutput:
    """Rotate the cookie; a reused cookie revokes its entire family."""
    secret = _signing_secret()
    raw = request.cookies.get(COOKIE_NAME)
    result = rotate(session, raw) if raw else None
    if result is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    user_id, new_token = result
    _set_cookie(response, new_token)
    return AccessTokenOutput(access_token=access_token(user_id, secret))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, session: Annotated[Session, Depends(get_session)]) -> Response:
    """Revoke the refresh family and clear the client cookie."""
    logout_family(session, request.cookies.get(COOKIE_NAME))
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(
        COOKIE_NAME, path=COOKIE_PATH, httponly=True,
        secure=get_settings().refresh_cookie_secure, samesite="strict",
    )
    response.headers["Cache-Control"] = "no-store"
    return response