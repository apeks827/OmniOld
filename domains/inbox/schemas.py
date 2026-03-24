"""Inbox domain schemas (data shapes only)."""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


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
    capture_id: str = Field(
        ...,
        description="Unique identifier for the captured inbox item (UUID)",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    status: str = Field(
        ...,
        description="Current status of the inbox item",
        examples=["captured"]
    )