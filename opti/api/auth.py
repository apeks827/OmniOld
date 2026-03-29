"""Telegram WebApp authentication helpers and dependency."""

from __future__ import annotations

import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qsl

import jwt
from fastapi import HTTPException, Request, status

from opti.core.config import get_settings

ALLOWED_TELEGRAM_USER_ID = "105517177"
SESSION_COOKIE_NAME = "session_token"
SESSION_MAX_AGE_SECONDS = 60 * 60 * 24
SESSION_ALGORITHM = "HS256"


def _unauthorized(detail: str, *, status_code: int = status.HTTP_401_UNAUTHORIZED) -> HTTPException:
    return HTTPException(status_code=status_code, detail=detail)


def validate_telegram_webapp_init_data(init_data: str) -> dict[str, Any]:
    """Validate Telegram WebApp initData and return parsed user payload."""
    settings = get_settings()
    if not settings.telegram_bot_token:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="telegram_bot_token is not configured",
        )

    if not init_data:
        raise _unauthorized("Missing Telegram init data", status_code=status.HTTP_400_BAD_REQUEST)

    parsed_items = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed_items.pop("hash", None)
    if not received_hash:
        raise _unauthorized(
            "Missing Telegram init data hash", status_code=status.HTTP_400_BAD_REQUEST
        )

    auth_date_raw = parsed_items.get("auth_date")
    if not auth_date_raw:
        raise _unauthorized("Missing Telegram auth_date", status_code=status.HTTP_400_BAD_REQUEST)

    try:
        auth_date = datetime.fromtimestamp(int(auth_date_raw), tz=UTC)
    except (TypeError, ValueError) as exc:
        raise _unauthorized(
            "Invalid Telegram auth_date", status_code=status.HTTP_400_BAD_REQUEST
        ) from exc

    if datetime.now(tz=UTC) - auth_date > timedelta(hours=24):
        raise _unauthorized(
            "Telegram init data has expired", status_code=status.HTTP_401_UNAUTHORIZED
        )

    data_check_string = "\n".join(
        f"{key}={value}" for key, value in sorted(parsed_items.items(), key=lambda item: item[0])
    )
    secret_key = hmac.new(
        b"WebAppData", settings.telegram_bot_token.encode("utf-8"), hashlib.sha256
    ).digest()
    expected_hash = hmac.new(
        secret_key, data_check_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected_hash, received_hash):
        raise _unauthorized(
            "Invalid Telegram init data signature", status_code=status.HTTP_401_UNAUTHORIZED
        )

    user_raw = parsed_items.get("user")
    if not user_raw:
        raise _unauthorized(
            "Missing Telegram user payload", status_code=status.HTTP_400_BAD_REQUEST
        )

    try:
        user_data = json.loads(user_raw)
    except json.JSONDecodeError as exc:
        raise _unauthorized(
            "Invalid Telegram user payload", status_code=status.HTTP_400_BAD_REQUEST
        ) from exc

    user_id = str(user_data.get("id", ""))
    if user_id != ALLOWED_TELEGRAM_USER_ID:
        raise _unauthorized("Telegram user is not allowed", status_code=status.HTTP_403_FORBIDDEN)

    return user_data


def create_session_token(user_id: str) -> str:
    """Create a signed JWT session token with 24 hour expiry."""
    settings = get_settings()
    issued_at = datetime.now(tz=UTC)
    payload = {
        "sub": user_id,
        "user_id": user_id,
        "iat": issued_at,
        "exp": issued_at + timedelta(seconds=SESSION_MAX_AGE_SECONDS),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=SESSION_ALGORITHM)


def verify_session_token(token: str) -> dict[str, Any]:
    """Verify a session JWT and return its payload."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[SESSION_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise _unauthorized("Session token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise _unauthorized("Invalid session token") from exc

    user_id = str(payload.get("user_id") or payload.get("sub") or "")
    if user_id != ALLOWED_TELEGRAM_USER_ID:
        raise _unauthorized("Session user is not allowed", status_code=status.HTTP_403_FORBIDDEN)
    return payload


def require_telegram_auth(request: Request) -> dict[str, Any]:
    """Authorize request using existing session cookie or Telegram init data header."""
    session_token = request.cookies.get(SESSION_COOKIE_NAME)
    if session_token:
        return verify_session_token(session_token)

    init_data = request.headers.get("X-Telegram-InitData")
    if not init_data:
        raise _unauthorized("Telegram authentication required")

    user_data = validate_telegram_webapp_init_data(init_data)
    request.state.session_token = create_session_token(str(user_data["id"]))
    request.state.telegram_user = user_data
    return user_data


__all__ = [
    "ALLOWED_TELEGRAM_USER_ID",
    "SESSION_COOKIE_NAME",
    "SESSION_MAX_AGE_SECONDS",
    "create_session_token",
    "require_telegram_auth",
    "validate_telegram_webapp_init_data",
    "verify_session_token",
]
