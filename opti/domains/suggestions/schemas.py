"""Suggestion domain schemas (data shapes only)."""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from opti.domains.suggestions.models import SuggestionType, SuggestionStatus, SuggestionPriority


class SuggestionBase(BaseModel):
    """Base suggestion schema."""
    type: SuggestionType = Field(
        ...,
        description="Type of suggestion",
        examples=["task", "calendar_slot", "priority_recommendation", "deadline_reminder"]
    )
    title: str = Field(
        ..., 
        min_length=1, 
        max_length=200,
        description="Suggestion title (1-200 characters)",
        examples=["Schedule weekly planning session", "Consider time blocking for focused work", "Review upcoming deadlines"]
    )
    description: Optional[str] = Field(
        None, 
        max_length=2000,
        description="Optional suggestion description (up to 2000 characters)",
        examples=["Based on your task patterns, scheduling a weekly planning session can improve productivity", "Time blocking can help maintain focus during busy periods"]
    )
    priority: Optional[SuggestionPriority] = Field(
        None,
        description="Suggestion priority level",
        examples=["low", "medium", "high", "urgent"]
    )
    source_data: Optional[Dict[str, Any]] = Field(
        None,
        description="Source data used to generate this suggestion",
        examples=[{"task_patterns": ["weekly_review"], "frequency": "weekly"}]
    )
    status: Optional[SuggestionStatus] = Field(
        None,
        description="Suggestion status",
        examples=["pending", "accepted", "rejected"]
    )


class SuggestionCreate(SuggestionBase):
    """Schema for creating a new suggestion."""
    priority: SuggestionPriority = Field(
        SuggestionPriority.MEDIUM,
        description="Suggestion priority level (defaults to medium)",
        examples=["low", "medium", "high", "urgent"]
    )
    status: SuggestionStatus = Field(
        SuggestionStatus.PENDING,
        description="Initial suggestion status (defaults to pending)",
        examples=["pending"]
    )


class SuggestionUpdate(BaseModel):
    """Schema for updating a suggestion."""
    title: Optional[str] = Field(
        None, 
        min_length=1, 
        max_length=200,
        description="Updated suggestion title (1-200 characters)",
        examples=["Updated suggestion title"]
    )
    description: Optional[str] = Field(
        None, 
        max_length=2000,
        description="Updated suggestion description (up to 2000 characters)",
        examples=["Updated suggestion description with more details"]
    )
    priority: Optional[SuggestionPriority] = Field(
        None,
        description="Updated suggestion priority level",
        examples=["low", "medium", "high", "urgent"]
    )
    status: Optional[SuggestionStatus] = Field(
        None,
        description="Updated suggestion status",
        examples=["pending", "accepted", "rejected"]
    )


class SuggestionResponse(SuggestionBase):
    """Schema for suggestion response."""
    id: str = Field(
        ...,
        description="Unique suggestion identifier (UUID)",
        examples=["123e4567-e89b-12d3-a456-426614174000", "a1b2c3d4-e5f6-7890-1234-567890abcdef"]
    )
    created_at: datetime = Field(
        ...,
        description="Suggestion creation timestamp in ISO 8601 format",
        examples=["2024-12-31T23:59:59"]
    )
    updated_at: datetime = Field(
        ...,
        description="Suggestion last update timestamp in ISO 8601 format",
        examples=["2024-12-31T23:59:59"]
    )

    model_config = ConfigDict(from_attributes=True)


class SuggestionListResponse(BaseModel):
    """Schema for list of suggestions response."""
    suggestions: list[SuggestionResponse] = Field(
        ...,
        description="List of suggestions",
        examples=[[{
            "id": "123e4567-e89b-12d3-a456-426614174000",
            "type": "task",
            "title": "Schedule weekly planning session",
            "description": "Based on your task patterns, scheduling a weekly planning session can improve productivity",
            "priority": "medium",
            "source_data": {"task_patterns": ["weekly_review"], "frequency": "weekly"},
            "status": "pending",
            "created_at": "2024-12-31T23:59:59",
            "updated_at": "2024-12-31T23:59:59"
        }]]
    )
    total: int = Field(
        ...,
        description="Total number of suggestions matching the query",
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