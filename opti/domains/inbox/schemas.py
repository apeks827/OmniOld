"""Inbox domain schemas (data shapes only)."""

from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from opti.domains.tasks.models import TaskPriority


class InboxCaptureRequest(BaseModel):
    """Request schema for capturing a new inbox item."""
    text: str = Field(
        ..., 
        min_length=1, 
        max_length=5000,
        description="Raw user input text to be captured",
        examples=["Call John about the meeting tomorrow", "Remember to buy milk and bread"]
    )


class InboxCaptureResponse(BaseModel):
    """Response schema for a captured inbox item."""
    id: str = Field(
        ...,
        description="Unique identifier for the captured inbox item (UUID)",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    status: str = Field(
        ...,
        description="Current status of the inbox item",
        examples=["captured"]
    )


class InboxItemResponse(BaseModel):
    """Response schema for a single inbox item."""
    id: str = Field(..., description="Unique inbox item identifier (UUID)")
    text: str = Field(..., description="Original captured text")
    source: str = Field(..., description="Source of the capture")
    status: str = Field(..., description="Current status of the item")
    task_draft_json: Optional[str] = Field(None, description="Enriched task draft data")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class InboxListResponse(BaseModel):
    """Response schema for a list of inbox items."""
    items: List[InboxItemResponse] = Field(..., description="List of inbox items")
    total: int = Field(..., description="Total number of items")
    limit: int = Field(..., description="Requested limit")
    offset: int = Field(..., description="Requested offset")


class MaterializeRequest(BaseModel):
    """Request schema for materializing an inbox item into a task."""
    title: Optional[str] = Field(None, description="Override task title")
    description: Optional[str] = Field(None, description="Override task description")
    priority: Optional[TaskPriority] = Field(None, description="Override task priority")
    due_date: Optional[datetime] = Field(None, description="Override task due date")


class MaterializeResponse(BaseModel):
    """Response schema for a materialized task."""
    task_id: str = Field(..., description="ID of the newly created task")
    inbox_item_id: str = Field(..., description="ID of the source inbox item")
    status: str = Field(..., description="Status of the inbox item (should be materialized)")
