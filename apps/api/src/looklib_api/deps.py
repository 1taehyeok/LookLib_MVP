from __future__ import annotations

from collections.abc import Generator

from fastapi import Header

from looklib_db.config import get_settings
from looklib_db.database import get_session_factory

from .errors import AppError


def get_db() -> Generator:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


def require_admin(authorization: str | None = Header(default=None)) -> str:
    settings = get_settings()
    if not authorization or not authorization.startswith("Bearer "):
        raise AppError(status_code=401, code="unauthorized", message="Missing bearer token")
    token = authorization.removeprefix("Bearer ").strip()
    if token != settings.static_admin_token:
        raise AppError(status_code=401, code="unauthorized", message="Invalid bearer token")
    return settings.admin_username
