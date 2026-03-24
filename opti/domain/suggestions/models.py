"""Domain models for suggestions."""
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class SuggestionStatus:
    """Valid suggestion statuses."""
    
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"


class SuggestionType:
    """Types of suggestions."""
    
    SCHEDULE_TASK = "schedule_task"
    CHANGE_PRIORITY = "change_priority"
    CREATE_TASK = "create_task"
    OPTIMIZE_SCHEDULE = "optimize_schedule"
    REMINDER = "reminder"


class Suggestion(BaseModel):
    """Domain model for suggestions."""
    
    id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    trigger_context: Dict[str, Any]  # Context that triggered the suggestion
    suggested_task: Optional[Dict[str, Any]] = None  # Task-related suggestion
    suggested_slot: Optional[Dict[str, Any]] = None  # Calendar slot suggestion
    reasoning: str  # Why this suggestion was made
    confidence: float = Field(ge=0.0, le=1.0)  # Confidence score
    status: str = Field(default=SuggestionStatus.PENDING)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime  # When suggestion becomes irrelevant
    responded_at: Optional[datetime] = None
    response_action: Optional[str] = None  # What user did with it
    metadata: Optional[Dict[str, Any]] = None  # Additional data


class SuggestionCreate(BaseModel):
    """Request model for creating a suggestion."""
    
    trigger_context: Dict[str, Any]
    suggested_task: Optional[Dict[str, Any]] = None
    suggested_slot: Optional[Dict[str, Any]] = None
    reasoning: str = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)
    expires_at: datetime
    metadata: Optional[Dict[str, Any]] = None


class SuggestionResponse(BaseModel):
    """Response model for suggestion actions."""
    
    action: str = Field(pattern="^(accepted|rejected)$")
    feedback: Optional[str] = None  # Optional user feedback
