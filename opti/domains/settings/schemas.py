"""Settings domain schemas (data shapes only)."""

from typing import Optional
from pydantic import BaseModel, Field


class SettingBase(BaseModel):
    """Base setting schema."""
    key: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Setting key (1-100 characters)",
        examples=["theme", "notifications_enabled", "language"]
    )
    value: str = Field(
        ...,
        max_length=5000,
        description="Setting value (up to 5000 characters)",
        examples=["dark", "true", "en"]
    )


class SettingUpdate(BaseModel):
    """Schema for updating a setting."""
    value: str = Field(
        ...,
        max_length=5000,
        description="Updated setting value (up to 5000 characters)",
        examples=["light", "false", "ru"]
    )


class SettingResponse(SettingBase):
    """Schema for setting response."""
    updated_at: str = Field(
        ...,
        description="Last update timestamp in ISO 8601 format",
        examples=["2024-12-31T23:59:59"]
    )


class SettingsListResponse(BaseModel):
    """Schema for list of settings response."""
    settings: list[SettingResponse] = Field(
        ...,
        description="List of all settings",
        examples=[[{
            "key": "theme",
            "value": "dark",
            "updated_at": "2024-12-31T23:59:59"
        }]]
    )
    total: int = Field(
        ...,
        description="Total number of settings",
        examples=[5]
    )
