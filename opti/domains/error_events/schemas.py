"""Error events domain schemas."""

from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field, ConfigDict

from opti.domains.error_events.models import ErrorLevel, ErrorSource


class FrontendErrorReport(BaseModel):
    """Schema for frontend error report."""
    
    error_type: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Error type or name",
        examples=["TypeError", "NetworkError", "ValidationError"]
    )
    message: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Error message",
        examples=["Cannot read property 'x' of undefined", "Network request failed"]
    )
    level: ErrorLevel = Field(
        default=ErrorLevel.ERROR,
        description="Error severity level",
        examples=["ERROR", "WARNING", "CRITICAL"]
    )
    context: Optional[dict[str, Any]] = Field(
        None,
        description="Additional error context (user agent, route, component, etc.)",
        examples=[{
            "user_agent": "Mozilla/5.0...",
            "route": "/tasks",
            "component": "TaskList",
            "recent_actions": ["click_button", "submit_form"]
        }]
    )
    stack_trace: Optional[str] = Field(
        None,
        max_length=10000,
        description="Error stack trace",
        examples=["Error: Cannot read property...\n  at TaskList.vue:42\n  at ..."]
    )
    correlation_id: Optional[str] = Field(
        None,
        description="Correlation ID from API request",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    user_id: Optional[str] = Field(
        None,
        description="User ID if available",
        examples=["user_123"]
    )
    session_id: Optional[str] = Field(
        None,
        description="Session ID if available",
        examples=["session_abc"]
    )
    timestamp: Optional[datetime] = Field(
        None,
        description="Error timestamp (ISO 8601)",
        examples=["2024-12-31T23:59:59"]
    )


class ErrorEventResponse(BaseModel):
    """Schema for error event response."""
    
    id: str = Field(
        ...,
        description="Error event ID",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    timestamp: datetime = Field(
        ...,
        description="Error timestamp",
        examples=["2024-12-31T23:59:59"]
    )
    level: ErrorLevel = Field(
        ...,
        description="Error severity level",
        examples=["ERROR", "WARNING", "CRITICAL"]
    )
    source: ErrorSource = Field(
        ...,
        description="Error source",
        examples=["backend", "frontend"]
    )
    error_type: str = Field(
        ...,
        description="Error type",
        examples=["TypeError", "DatabaseError"]
    )
    message: str = Field(
        ...,
        description="Error message",
        examples=["Cannot read property 'x' of undefined"]
    )
    context: Optional[dict[str, Any]] = Field(
        None,
        description="Error context"
    )
    stack_trace: Optional[str] = Field(
        None,
        description="Error stack trace"
    )
    correlation_id: Optional[str] = Field(
        None,
        description="Correlation ID",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    user_id: Optional[str] = Field(
        None,
        description="User ID"
    )
    session_id: Optional[str] = Field(
        None,
        description="Session ID"
    )
    created_at: Optional[datetime] = Field(
        None,
        description="Record creation timestamp"
    )

    model_config = ConfigDict(from_attributes=True)


class ErrorEventListResponse(BaseModel):
    """Schema for error event list response."""
    
    events: list[ErrorEventResponse] = Field(
        ...,
        description="List of error events"
    )
    total: int = Field(
        ...,
        description="Total count"
    )
    limit: int = Field(
        ...,
        description="Page limit"
    )
    offset: int = Field(
        ...,
        description="Page offset"
    )


class ErrorStatsResponse(BaseModel):
    """Schema for error statistics response."""
    
    total_count: int = Field(
        ...,
        description="Total error count"
    )
    recent_count: int = Field(
        ...,
        description="Recent error count"
    )
    by_level: dict[str, int] = Field(
        ...,
        description="Error count by level"
    )
    by_source: dict[str, int] = Field(
        ...,
        description="Error count by source"
    )
    by_error_type: dict[str, int] = Field(
        ...,
        description="Error count by type"
    )


class BulkFrontendErrorReport(BaseModel):
    """Schema for bulk frontend error reporting."""
    
    errors: list[FrontendErrorReport] = Field(
        ...,
        min_length=1,
        max_length=100,
        description="List of error reports (1-100)"
    )


__all__ = [
    "FrontendErrorReport",
    "ErrorEventResponse",
    "ErrorEventListResponse",
    "ErrorStatsResponse",
    "BulkFrontendErrorReport",
]
