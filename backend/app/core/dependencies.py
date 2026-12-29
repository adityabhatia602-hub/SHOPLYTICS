"""Shared FastAPI dependencies: database session, current user, current business."""

from typing import Any

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationError
from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models.business import Business
from app.models.revoked_token import RevokedToken
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.api_v1_prefix}/auth/login",
    auto_error=False,
)


def get_token_payload(
    token: str | None = Depends(oauth2_scheme),
) -> dict[str, Any]:
    """Decode the bearer token and return its payload."""
    if not token:
        raise AuthenticationError("Not authenticated.")
    return decode_access_token(token)


def _is_revoked(db: Session, jti: str) -> bool:
    return db.scalar(select(RevokedToken.jti).where(RevokedToken.jti == jti)) is not None


def get_current_user(
    payload: dict[str, Any] = Depends(get_token_payload),
    db: Session = Depends(get_db),
) -> User:
    """Return the authenticated user from the bearer token."""
    if _is_revoked(db, payload["jti"]):
        raise AuthenticationError("Session has been logged out.")

    user = db.get(User, payload["sub"])
    if user is None:
        raise AuthenticationError("User no longer exists.")
    return user


def get_current_business(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Business:
    """Return the active business for the authenticated user.

    Every module must scope its queries to this business_id so that one
    business can never read or change another business's data.
    """
    business = db.scalar(
        select(Business)
        .where(Business.owner_id == user.user_id)
        .order_by(Business.created_at)
        .limit(1)
    )
    if business is None:
        raise AuthenticationError("No business is linked to this account.")
    return business
