"""Inbox domain schemas (data shapes only)."""

from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional, List, Dict
from opti.domains.tasks.models import TaskPriority


class TaskDraft(BaseModel):
    """Draft task extracted from user input."""
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    priority: str = "medium"
    due_date: Optional[datetime] = None
    tags: Optional[List[str]] = None
    deadline_hint: Optional[str] = None
    estimated_duration_minutes: Optional[int] = Field(None, ge=1, le=1440)

    @field_validator('priority')
    @classmethod
    def validate_priority(cls, v: str) -> str:
        """Ensure priority is lowercase and valid."""
        if v:
            v = v.lower()
            if v not in ['low', 'medium', 'high', 'urgent']:
                return 'medium'
        return v or 'medium'


class Confidence(BaseModel):
    """Confidence metrics for LLM enrichment."""
    score: float = Field(..., ge=0.0, le=1.0, description="Overall confidence score")
    dimensions: Dict[str, float] = Field(default_factory=dict, description="Per-dimension confidence scores")
    can_auto_materialize: bool = Field(..., description="Whether confidence is high enough for auto-materialization")
    reason: Optional[str] = Field(None, description="Human-readable explanation of confidence assessment")


class EnrichedTaskDraft(BaseModel):
    """Enriched task draft with confidence gating."""
    version: str = Field(default="1.1", description="Schema version for compatibility")
    task: TaskDraft
    confidence: Confidence
    metadata: Dict = Field(default_factory=dict, description="Additional metadata (model, timestamp, etc.)")

    @field_validator('version')
    @classmethod
    def validate_version(cls, v: str) -> str:
        """Ensure version is present."""
        return v or "1.1"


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
    estimated_duration_minutes: Optional[int] = Field(None, ge=1, le=1440, description="Override task duration")


class MaterializeResponse(BaseModel):
    """Response schema for a materialized task."""
    task_id: str = Field(..., description="ID of the newly created task")
    inbox_item_id: str = Field(..., description="ID of the source inbox item")
    status: str = Field(..., description="Status of the inbox item (should be materialized)")
