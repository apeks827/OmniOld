"""Telegram auth endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from opti.api.auth import (
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE_SECONDS,
    create_session_token,
    validate_telegram_webapp_init_data,
)
from opti.api.deps import require_auth_or_local_bypass

router = APIRouter(prefix="/auth", tags=["auth"])


class TelegramAuthRequest(BaseModel):
    init_data: str = Field(min_length=1)


class TelegramAuthResponse(BaseModel):
    ok: bool
    user_id: str


@router.post("/telegram/login", response_model=TelegramAuthResponse)
async def telegram_login(payload: TelegramAuthRequest, response: Response) -> TelegramAuthResponse:
    """Validate Telegram init data and issue a secure session cookie."""
    user_data = validate_telegram_webapp_init_data(payload.init_data)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=create_session_token(str(user_data["id"])),
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=SESSION_MAX_AGE_SECONDS,
    )
    return TelegramAuthResponse(ok=True, user_id=str(user_data["id"]))


@router.get("/telegram/session", response_model=TelegramAuthResponse)
async def telegram_session(
    auth_data: dict = Depends(require_auth_or_local_bypass),
) -> TelegramAuthResponse:
    """Validate the active Telegram-authenticated session or local dev bypass session."""
    user_id = str(auth_data.get("user_id") or auth_data.get("sub") or auth_data.get("id"))
    return TelegramAuthResponse(ok=True, user_id=user_id)
