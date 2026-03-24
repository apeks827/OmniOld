"""Domain models for calendar management."""
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator


class SlotType:
    """Valid calendar slot types."""

    MEETING = "meeting"
    TASK_EXECUTION = "task_execution"
    BREAK = "break"
    FOCUS_BLOCK = "focus_block"
    EVENT = "event"


class SlotStatus:
    """Valid calendar slot statuses."""

    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"


_SLOT_TYPE_PATTERN = (
    f"^({'|'.join([SlotType.MEETING, SlotType.TASK_EXECUTION, SlotType.BREAK, SlotType.FOCUS_BLOCK, SlotType.EVENT])})$"
)
_SLOT_STATUS_PATTERN = (
    f"^({'|'.join([SlotStatus.SCHEDULED, SlotStatus.IN_PROGRESS, SlotStatus.COMPLETED, SlotStatus.CANCELLED, SlotStatus.RESCHEDULED])})$"
)


class CalendarSlot(BaseModel):
    """Domain model for calendar slots."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    start_time: datetime
    end_time: datetime
    slot_type: str = Field(default=SlotType.EVENT, pattern=_SLOT_TYPE_PATTERN)
    priority: int = Field(default=3, ge=1, le=5)
    status: str = Field(default=SlotStatus.SCHEDULED, pattern=_SLOT_STATUS_PATTERN)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def validate_time_range(self) -> "CalendarSlot":
        """Validate that end_time is after start_time."""
        if self.end_time <= self.start_time:
            raise ValueError("End time must be after start time")
        return self


class CalendarSlotCreate(BaseModel):
    """Request model for creating a calendar slot."""

    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    start_time: datetime
    end_time: datetime
    slot_type: str = Field(pattern=_SLOT_TYPE_PATTERN)
    priority: int = Field(default=3, ge=1, le=5)
    status: str = Field(default=SlotStatus.SCHEDULED, pattern=_SLOT_STATUS_PATTERN)

    @model_validator(mode="after")
    def validate_time_range(self) -> "CalendarSlotCreate":
        """Validate that end_time is after start_time."""
        if self.end_time <= self.start_time:
            raise ValueError("End time must be after start time")
        return self


class CalendarSlotUpdate(BaseModel):
    """Request model for updating a calendar slot."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    slot_type: Optional[str] = Field(default=None, pattern=_SLOT_TYPE_PATTERN)
    priority: Optional[int] = Field(default=None, ge=1, le=5)
    status: Optional[str] = Field(default=None, pattern=_SLOT_STATUS_PATTERN)

    @model_validator(mode="after")
    def validate_time_range(self) -> "CalendarSlotUpdate":
        """Validate that end_time is after start_time when both are provided."""
        if self.start_time is not None and self.end_time is not None and self.end_time <= self.start_time:
            raise ValueError("End time must be after start time")
        return self


class RecurringCalendarSlotCreate(BaseModel):
    """Request model for creating recurring calendar slots."""

    slot: CalendarSlotCreate
    recurrence_pattern: str = Field(pattern=r"^(daily|weekly)$")
    count: int = Field(ge=1, le=100)

    @model_validator(mode="after")
    def validate_count(self) -> "RecurringCalendarSlotCreate":
        """Validate recurring slot count."""
        if self.count < 1:
            raise ValueError("Count must be at least 1")
        return self
