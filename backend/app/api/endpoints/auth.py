"""Authentication endpoints."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_token_payload
from app.database.connection import get_db
from app.models.user import User
from app.schemas.user import (
    AuthResponse,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    UserPublic,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user account and its first business",
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user, token, expires_at = auth_service.register_user(db, payload)
    return AuthResponse(access_token=token, expires_at=expires_at, user=user)


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Log in with email and password",
)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user = auth_service.authenticate_user(db, payload.email, payload.password)
    # Opportunistic cleanup: drop revoked-token records for expired tokens on
    # each successful login. No external scheduler is needed.
    auth_service.cleanup_expired_revoked_tokens(db)
    token, expires_at = auth_service.create_login_token(user)
    return AuthResponse(access_token=token, expires_at=expires_at, user=user)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Log out and revoke the current token",
)
def logout(
    token_payload: dict[str, Any] = Depends(get_token_payload),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    expires_at = None
    if token_payload.get("exp"):
        expires_at = datetime.fromtimestamp(int(token_payload["exp"]), tz=timezone.utc)
    auth_service.revoke_token(db, token_payload["jti"], expires_at)
    return MessageResponse(message="Logged out successfully.")


@router.get(
    "/me",
    response_model=UserPublic,
    summary="Get the authenticated user and active business",
)
def me(current_user: User = Depends(get_current_user)) -> UserPublic:
    return UserPublic.model_validate(current_user)
