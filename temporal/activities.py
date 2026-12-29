"""Temporal activities for the Shoplytics logout token revocation process.

Each activity lazily imports the backend function it wraps inside its body,
so importing this module needs no application dependencies. Payloads carry
only the token id (jti) and its expiry from the JWT, never the token itself.
"""

import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from temporalio import activity

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@dataclass
class RevocationRequest:
    """The claims needed to revoke a session. Never the token itself."""

    jti: str
    expires_at: str | None = None


@activity.defn
async def check_token_revoked(jti: str) -> bool:
    """Step 1: return True when this token id is already in revoked_tokens."""
    from app.core.dependencies import _is_revoked
    from app.database.connection import SessionLocal

    db = SessionLocal()
    try:
        return _is_revoked(db, jti)
    finally:
        db.close()


@activity.defn
async def revoke_token(request: RevocationRequest) -> bool:
    """Step 2: record the token id as revoked. The jti is the idempotency key."""
    from app.database.connection import SessionLocal
    from app.services import auth_service

    expires_at = (
        datetime.fromisoformat(request.expires_at) if request.expires_at else None
    )
    db = SessionLocal()
    try:
        auth_service.revoke_token(db, request.jti, expires_at)
    finally:
        db.close()
    return True
