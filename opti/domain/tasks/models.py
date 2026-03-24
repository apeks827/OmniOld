"""Domain models for task management."""
from datetime import datetime, timezone
from typing import List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class TaskStatus:
    """Valid task statuses."""
    CAPTURED = "captured"
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    DELEGATED = "delegated"


class OwnershipClass:
    """Task ownership classes."""
    SYSTEM_OWNED = "system_owned"
    USER_DIRECT = "user_direct"


class Task(BaseModel):
    """Domain model for tasks."""
    
    id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    status: str = Field(default=TaskStatus.CAPTURED, pattern=f"^({'|'.join([TaskStatus.CAPTURED, TaskStatus.PLANNED, TaskStatus.IN_PROGRESS, TaskStatus.COMPLETED, TaskStatus.CANCELLED, TaskStatus.DELEGATED])})$")
    priority: int = Field(ge=1, le=5, default=3)
    estimated_duration: Optional[int] = None  # in minutes
    actual_duration: Optional[int] = None  # in minutes
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    due_date: Optional[datetime] = None
    source: str = Field(default="user_input")  # How the task was created
    source_ref: Optional[str] = None  # Reference to the original source
    ownership_class: str = Field(default=OwnershipClass.USER_DIRECT, pattern=f"^({'|'.join([OwnershipClass.SYSTEM_OWNED, OwnershipClass.USER_DIRECT])})$")
    parent_task_id: Optional[str] = None
    project_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    metadata: Optional[dict] = None  # Additional arbitrary data


class TaskCreate(BaseModel):
    """Request model for creating a task."""
    
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    priority: int = Field(ge=1, le=5, default=3)
    estimated_duration: Optional[int] = None  # in minutes
    due_date: Optional[datetime] = None
    tags: List[str] = Field(default_factory=list)
    source: str = Field(default="user_input")
    project_id: Optional[str] = None
    parent_task_id: Optional[str] = None


class TaskUpdate(BaseModel):
    """Request model for updating a task."""
    
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    status: Optional[str] = Field(None, pattern=f"^({'|'.join([TaskStatus.CAPTURED, TaskStatus.PLANNED, TaskStatus.IN_PROGRESS, TaskStatus.COMPLETED, TaskStatus.CANCELLED, TaskStatus.DELEGATED])})$")
    priority: Optional[int] = Field(None, ge=1, le=5)
    estimated_duration: Optional[int] = None  # in minutes
    actual_duration: Optional[int] = None  # in minutes
    completed_at: Optional[datetime] = None
    due_date: Optional[datetime] = None
    tags: Optional[List[str]] = None
    project_id: Optional[str] = None
    parent_task_id: Optional[str] = None