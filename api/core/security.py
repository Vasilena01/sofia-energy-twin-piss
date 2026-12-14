"""Minimal bearer-token auth for admin endpoints."""
from fastapi import Header, HTTPException, status

from api.core.config import settings


def require_admin(authorization: str | None = Header(default=None)) -> None:
    expected = f"Bearer {settings.admin_token}"
    if authorization != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing admin token",
        )
