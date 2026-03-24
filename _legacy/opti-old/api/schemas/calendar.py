"""API request/response schemas for calendar."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from opti.domain.calendar.models import SlotType, SlotStatus


class CalendarSlotCreateRequest(BaseModel):
    """Request schema for creating a calendar slot."""
    
    title: str = Field(min_length=1, max_length=255, description="Slot title")
    description: Optional[str] = Field(None, max_length=1000, description="Slot description")
    start_time: datetime = Field(description="Start time of the slot")
    end_time: datetime = Field(description="End time of the slot")
    slot_type: str = Field(description="Type of the slot")
    priority: int = Field(ge=1, le=5, default=3, description="Priority (1=highest, 5=lowest)")
    status: str = Field(default=SlotStatus.SCHEDULED, description="Status of the slot")


class CalendarSlotUpdateRequest(BaseModel):
    """Request schema for updating a calendar slot."""
    
    title: Optional[str] = Field(None, min_length=1, max_length=255, description="Slot title")
    description: Optional[str] = Field(None, max_length=1000, description="Slot description")
    start_time: Optional[datetime] = Field(None, description="Start time of the slot")
    end_time: Optional[datetime] = Field(None, description="End time of the slot")
    slot_type: Optional[str] = Field(None, description="Type of the slot")
    priority: Optional[int] = Field(None, ge=1, le=5, description="Priority (1=highest, 5=lowest)")
    status: Optional[str] = Field(None, description="Status of the slot")


class CalendarSlotResponse(BaseModel):
    """Response schema for a calendar slot."""
    
    id: str
    user_id: str
    title: str
    description: Optional[str]
    start_time: datetime
    end_time: datetime
    slot_type: str
    priority: int
    status: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class CalendarSlotListResponse(BaseModel):
    """Response schema for calendar slot list."""
    
    slots: List[CalendarSlotResponse]
    total: int
    limit: int
    offset: int


class ConflictCheckResponse(BaseModel):
    """Response schema for conflict check."""
    
    has_conflict: bool
    conflicts: List[CalendarSlotResponse] = []


class RecurringSlotCreateRequest(BaseModel):
    """Request schema for creating recurring calendar slots."""
    
    base_slot: CalendarSlotCreateRequest
    recurrence_pattern: str = Field(pattern=r"^(daily|weekly|monthly)$", description="Recurrence pattern")
    count: int = Field(ge=1, le=100, description="Number of occurrences")


class CalendarSlotFilter(BaseModel):
    """Filter parameters for calendar slots."""
    
    start_date: Optional[datetime] = Field(None, description="Filter slots starting after this date")
    end_date: Optional[datetime] = Field(None, description="Filter slots ending before this date")
    slot_type: Optional[str] = Field(None, description="Filter by slot type")
    status: Optional[str] = Field(None, description="Filter by slot status")
    limit: int = Field(100, le=1000, description="Limit number of results")
    offset: int = Field(0, description="Offset for pagination")