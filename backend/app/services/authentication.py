"""Credential verification and transactional refresh rotation."""

import hashlib
import secrets
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import func, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from app.models import RefreshToken, User

ACCESS_SECONDS = 900
REFRESH_SECONDS = 30 * 24 * 60 * 60
_hasher = PasswordHasher()
_dummy_hash = _hasher.hash(secrets.token_urlsafe(32))


def authenticate(session: Session, email: str, password: str) -> User | None:
    """Check credentials without distinguishing absent and invalid accounts publicly."""
    user = session.scalar(select(User).where(func.lower(User.email) == email.casefold()))
    candidate_hash = user.password_hash if user and user.password_hash else _dummy_hash
    valid: bool
    try:
        valid = _hasher.verify(candidate_hash, password)
    except (VerificationError, InvalidHashError):
        valid = False
    return user if user and user.password_hash and valid else None


def access_token(user_id: int, secret: str) -> str:
    """Issue a 15-minute JWT using PyJWT and the configured signing key."""
    now = datetime.now(UTC)
    return jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(seconds=ACCESS_SECONDS)},
        secret,
        algorithm="HS256",
    )


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _new_token(session: Session, user_id: int, family_id: str) -> str:
    raw = secrets.token_urlsafe(32)
    session.add(
        RefreshToken(
            user_id=user_id,
            family_id=family_id,
            token_hash=_digest(raw),
            expires_at=int(time.time()) + REFRESH_SECONDS,
            revoked=False,
        )
    )
    return raw


def start_session(session: Session, user_id: int) -> str:
    """Create and persist a new independent refresh family."""
    raw = _new_token(session, user_id, uuid4().hex)
    session.commit()
    return raw


def rotate(session: Session, raw: str) -> tuple[int, str] | None:
    """Consume once; reuse of a consumed token revokes the whole family."""
    token = session.scalar(select(RefreshToken).where(RefreshToken.token_hash == _digest(raw)))
    if token is None:
        return None
    if token.revoked:
        session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == token.family_id).values(revoked=True)
        )
        session.commit()
        return None
    if token.expires_at <= int(time.time()):
        return None
    consumed = session.execute(
        update(RefreshToken)
        .where(RefreshToken.id == token.id, RefreshToken.revoked.is_(False))
        .values(revoked=True)
    )
    assert isinstance(consumed, CursorResult)
    if consumed.rowcount != 1:
        session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == token.family_id).values(revoked=True)
        )
        session.commit()
        return None
    raw_next = _new_token(session, token.user_id, token.family_id)
    session.commit()
    return token.user_id, raw_next


def logout_family(session: Session, raw: str | None) -> None:
    """Revoke a known refresh family; unknown tokens are harmless."""
    if not raw:
        return
    token = session.scalar(select(RefreshToken).where(RefreshToken.token_hash == _digest(raw)))
    if token is not None:
        session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == token.family_id).values(revoked=True)
        )
        session.commit()