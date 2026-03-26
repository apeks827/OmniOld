"""Task domain schemas (data shapes only)."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from opti.domains.tasks.models import TaskStatus, TaskPriority


class TaskBase(BaseModel):
    """Base task schema."""
    title: str = Field(
        ..., 
        min_length=1, 
        max_length=200,
        description="Task title (1-200 characters)",
        examples=["Buy groceries", "Complete project proposal", "Schedule dentist appointment"]
    )
    description: Optional[str] = Field(
        None, 
        max_length=2000,
        description="Optional task description (up to 2000 characters)",
        examples=["Weekly grocery shopping including fruits and vegetables", "Finalize Q1 project proposal with team"]
    )
    status: Optional[TaskStatus] = Field(
        None,
        description="Task status",
        examples=["pending", "in_progress", "completed", "cancelled"]
    )
    priority: Optional[TaskPriority] = Field(
        None,
        description="Task priority level",
        examples=["low", "medium", "high", "urgent"]
    )
    due_date: Optional[datetime] = Field(
        None,
        description="Task due date/time in ISO 8601 format",
        examples=["2024-12-31T23:59:59", "2025-06-15T10:30:00"]
    )
    estimated_duration_minutes: Optional[int] = Field(
        None,
        ge=1,
        le=1440,
        description="Estimated task duration in minutes",
        examples=[30, 60, 90, 120]
    )
    tags: Optional[List[str]] = Field(
        None,
        description="Task tags for categorization",
        examples=[["work", "urgent"], ["personal", "health"]]
    )


class TaskCreate(TaskBase):
    """Schema for creating a new task."""
    status: TaskStatus = Field(
        TaskStatus.PENDING,
        description="Initial task status (defaults to pending)",
        examples=["pending", "in_progress"]
    )
    priority: TaskPriority = Field(
        TaskPriority.MEDIUM,
        description="Task priority level (defaults to medium)",
        examples=["low", "medium", "high", "urgent"]
    )
    tags: Optional[List[str]] = Field(
        default_factory=list,
        description="Task tags for categorization (defaults to empty list)",
        examples=[["work", "urgent"], ["personal", "health"]]
    )


class TaskUpdate(BaseModel):
    """Schema for updating a task."""
    title: Optional[str] = Field(
        None, 
        min_length=1, 
        max_length=200,
        description="Updated task title (1-200 characters)",
        examples=["Updated task title"]
    )
    description: Optional[str] = Field(
        None, 
        max_length=2000,
        description="Updated task description (up to 2000 characters)",
        examples=["Updated task description with more details"]
    )
    status: Optional[TaskStatus] = Field(
        None,
        description="Updated task status",
        examples=["pending", "in_progress", "completed", "cancelled"]
    )
    priority: Optional[TaskPriority] = Field(
        None,
        description="Updated task priority level",
        examples=["low", "medium", "high", "urgent"]
    )
    due_date: Optional[datetime] = Field(
        None,
        description="Updated task due date/time in ISO 8601 format",
        examples=["2024-12-31T23:59:59", "2025-06-15T10:30:00"]
    )
    estimated_duration_minutes: Optional[int] = Field(
        None,
        ge=1,
        le=1440,
        description="Updated estimated task duration in minutes",
        examples=[30, 60, 90, 120]
    )
    tags: Optional[List[str]] = Field(
        None,
        description="Updated task tags for categorization",
        examples=[["work", "urgent"], ["personal", "health"]]
    )
    completed_at: Optional[datetime] = Field(
        None,
        description="Completion timestamp in ISO 8601 format",
        examples=["2024-12-31T23:59:59"]
    )


class TaskStatusUpdate(BaseModel):
    """Schema for updating task status."""
    status: TaskStatus = Field(
        ...,
        description="New task status",
        examples=["pending", "in_progress", "completed", "cancelled"]
    )


class TaskResponse(TaskBase):
    """Schema for task response."""
    id: str = Field(
        ...,
        description="Unique task identifier (UUID)",
        examples=["123e4567-e89b-12d3-a456-426614174000", "a1b2c3d4-e5f6-7890-1234-567890abcdef"]
    )
    completed_at: Optional[datetime] = Field(
        None,
        description="Completion timestamp in ISO 8601 format",
        examples=["2024-12-31T23:59:59"]
    )
    created_at: datetime = Field(
        ...,
        description="Task creation timestamp in ISO 8601 format",
        examples=["2024-12-31T23:59:59"]
    )
    updated_at: datetime = Field(
        ...,
        description="Task last update timestamp in ISO 8601 format",
        examples=["2024-12-31T23:59:59"]
    )
    inbox_item_id: Optional[str] = Field(
        None,
        description="Reference to the inbox item that created this task (for audit trail)",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )

    model_config = ConfigDict(from_attributes=True)


class ScoredTaskItem(BaseModel):
    """Schema for a task with scheduling score."""
    task: TaskResponse = Field(
        ...,
        description="Task details"
    )
    scheduling_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Scheduling priority score (0-100, higher = schedule sooner)"
    )


class ScoredTaskListResponse(BaseModel):
    """Schema for list of scored tasks response."""
    tasks: list[ScoredTaskItem] = Field(
        ...,
        description="List of tasks with scheduling scores, sorted by score descending"
    )
    total: int = Field(
        ...,
        description="Total number of scored tasks returned"
    )


class TaskListResponse(BaseModel):
    """Schema for list of tasks response."""
    tasks: list[TaskResponse] = Field(
        ...,
        description="List of tasks",
        examples=[[{
            "id": "123e4567-e89b-12d3-a456-426614174000",
            "title": "Sample task",
            "description": "Sample description",
            "status": "pending",
            "priority": "medium",
            "due_date": "2024-12-31T23:59:59",
            "estimated_duration_minutes": 90,
            "completed_at": None,
            "created_at": "2024-12-31T23:59:59",
            "updated_at": "2024-12-31T23:59:59"
        }]]
    )
    total: int = Field(
        ...,
        description="Total number of tasks matching the query",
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


class TaskUpdatePayload(BaseModel):
    """Internal compatibility alias placeholder."""
    pass


__all__ = [
    "TaskBase",
    "TaskCreate",
    "TaskUpdate",
    "TaskStatusUpdate",
    "TaskResponse",
    "TaskListResponse",
    "ScoredTaskItem",
    "ScoredTaskListResponse",
]
