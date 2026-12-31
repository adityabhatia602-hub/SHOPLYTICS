"""Authentication business logic: registration, login and token revocation."""

from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.business import Business
from app.models.revoked_token import RevokedToken
from app.models.user import User
from app.schemas.user import RegisterRequest


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == normalize_email(email)))


def register_user(
    db: Session, data: RegisterRequest
) -> tuple[User, str, datetime]:
    """Create a user with an owned business and return an access token."""
    email = normalize_email(data.email)
    if get_user_by_email(db, email) is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        name=data.name.strip(),
        email=email,
        password_hash=hash_password(data.password),
    )
    business = Business(
        owner=user,
        business_name=data.business_name.strip(),
        business_type=data.business_type.strip() if data.business_type else None,
        location=data.location.strip() if data.location else None,
    )
    db.add(user)
    db.add(business)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("An account with this email already exists.")
    db.refresh(user)

    token, _, expires_at = create_access_token(str(user.user_id))
    return user, token, expires_at


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Validate email and password, returning the user on success."""
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        raise AuthenticationError("Invalid email or password.")
    return user


def create_login_token(user: User) -> tuple[str, datetime]:
    token, _, expires_at = create_access_token(str(user.user_id))
    return token, expires_at


def cleanup_expired_revoked_tokens(db: Session) -> int:
    """Delete revoked-token records whose token has already expired.

    Rows without an expiry time and rows that expire now or later are kept, so
    an active revocation is never removed. Uses one indexed DELETE statement
    on revoked_tokens.expires_at. Returns the number of deleted rows.
    """
    result = db.execute(
        delete(RevokedToken).where(
            RevokedToken.expires_at.is_not(None),
            RevokedToken.expires_at < datetime.now(timezone.utc),
        )
    )
    db.commit()
    return int(result.rowcount or 0)


def revoke_token(db: Session, jti: str, expires_at: datetime | None) -> None:
    """Record a token id as revoked so logout takes effect immediately."""
    cleanup_expired_revoked_tokens(db)
    if db.get(RevokedToken, jti) is not None:
        return
    db.add(RevokedToken(jti=jti, expires_at=expires_at))
    db.commit()
