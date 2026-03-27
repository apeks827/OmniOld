"""Calendar domain schemas (data shapes only)."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CalendarSlotBase(BaseModel):
    """Base calendar slot schema."""
    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Slot title (1-200 characters)",
        examples=["Team meeting", "Doctor appointment", "Gym session"]
    )
    description: Optional[str] = Field(
        None,
        max_length=2000,
        description="Optional slot description (up to 2000 characters)",
        examples=["Weekly team sync to discuss project progress", "Annual physical checkup"]
    )
    start_time: datetime = Field(
        ...,
        description="Slot start time in ISO 8601 format",
        examples=["2024-12-31T10:00:00", "2025-06-15T14:30:00"]
    )
    end_time: datetime = Field(
        ...,
        description="Slot end time in ISO 8601 format",
        examples=["2024-12-31T11:00:00", "2025-06-15T15:30:00"]
    )
    location: Optional[str] = Field(
        None,
        max_length=200,
        description="Optional location",
        examples=["Conference Room A", "City Hospital", "Downtown Gym"]
    )
    all_day: bool = Field(
        False,
        description="Whether the slot is all day",
        examples=[True, False]
    )


class CalendarSlotCreate(CalendarSlotBase):
    """Schema for creating a new calendar slot."""
    pass


class CalendarSlotUpdate(BaseModel):
    """Schema for updating a calendar slot."""
    title: Optional[str] = Field(
        None,
        min_length=1,
        max_length=200,
        description="Updated slot title (1-200 characters)",
        examples=["Updated meeting title"]
    )
    description: Optional[str] = Field(
        None,
        max_length=2000,
        description="Updated slot description (up to 2000 characters)",
        examples=["Updated description with agenda"]
    )
    start_time: Optional[datetime] = Field(
        None,
        description="Updated start time in ISO 8601 format",
        examples=["2024-12-31T10:00:00"]
    )
    end_time: Optional[datetime] = Field(
        None,
        description="Updated end time in ISO 8601 format",
        examples=["2024-12-31T11:00:00"]
    )
    location: Optional[str] = Field(
        None,
        max_length=200,
        description="Updated location",
        examples=["New Conference Room"]
    )
    all_day: Optional[bool] = Field(
        None,
        description="Updated all day flag",
        examples=[True, False]
    )


class CalendarSlotResponse(CalendarSlotBase):
    """Schema for calendar slot response."""
    id: str = Field(
        ...,
        description="Unique slot identifier (UUID)",
        examples=["123e4567-e89b-12d3-a456-426614174000", "a1b2c3d4-e5f6-7890-1234-567890abcdef"]
    )
    created_at: datetime = Field(
        ...,
        description="Slot creation timestamp in ISO 8601 format",
        examples=["2024-12-31T09:00:00"]
    )
    updated_at: datetime = Field(
        ...,
        description="Slot last update timestamp in ISO 8601 format",
        examples=["2024-12-31T10:00:00"]
    )
    source: str = Field(
        default="opti",
        description=(
            "Source of the calendar slot: 'opti' for Opti-owned, "
            "'apple' for imported from Apple Calendar"
        ),
        examples=["opti", "apple"]
    )
    read_only: bool = Field(
        default=False,
        description="Whether this slot is read-only (true for imported Apple Calendar events)",
        examples=[False, True]
    )
    sync_status: Optional[str] = Field(
        default=None,
        description="Sync status if applicable: 'not_synced', 'pending', 'synced', 'failed'",
        examples=["synced", "pending", "failed"]
    )
    sync_error: Optional[str] = Field(
        default=None,
        description="Sync error message if sync failed",
        examples=[None, "Connection timeout"]
    )

    model_config = ConfigDict(from_attributes=True)


class CalendarSlotListResponse(BaseModel):
    """Schema for list of calendar slots response."""
    slots: list[CalendarSlotResponse] = Field(
        ...,
        description="List of calendar slots",
        examples=[[{
            "id": "123e4567-e89b-12d3-a456-426614174000",
            "title": "Team Meeting",
            "description": "Weekly sync",
            "start_time": "2024-12-31T10:00:00",
            "end_time": "2024-12-31T11:00:00",
            "location": "Conference Room A",
            "all_day": False,
            "created_at": "2024-12-31T09:00:00",
            "updated_at": "2024-12-31T10:00:00"
        }]]
    )
    total: int = Field(
        ...,
        description="Total number of slots matching the query",
        examples=[42]
    )
    limit: int = Field(
        ...,
        description="Requested page size limit",
        examples=[100]
    )
    offset: int = Field(
        ...,
        description="Requested page offset",
        examples=[0]
    )
