"""API request/response schemas for tasks."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class TaskCreateRequest(BaseModel):
    """Request schema for creating a task."""
    
    title: str = Field(min_length=1, max_length=200, description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    priority: int = Field(ge=1, le=5, default=3, description="Priority (1=highest, 5=lowest)")
    estimated_duration: Optional[int] = Field(None, ge=1, description="Estimated duration in minutes")
    due_date: Optional[datetime] = Field(None, description="Due date")
    tags: List[str] = Field(default_factory=list, description="Task tags")
    source: str = Field(default="user_input", description="How the task was created")
    project_id: Optional[str] = Field(None, description="Project ID")
    parent_task_id: Optional[str] = Field(None, description="Parent task ID")
    ownership_class: str = Field(default="user_direct", description="Task ownership class")


class TaskUpdateRequest(BaseModel):
    """Request schema for updating a task."""
    
    title: Optional[str] = Field(None, min_length=1, max_length=200, description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    status: Optional[str] = Field(None, description="Task status")
    priority: Optional[int] = Field(None, ge=1, le=5, description="Priority (1=highest, 5=lowest)")
    estimated_duration: Optional[int] = Field(None, ge=1, description="Estimated duration in minutes")
    actual_duration: Optional[int] = Field(None, ge=1, description="Actual duration in minutes")
    due_date: Optional[datetime] = Field(None, description="Due date")
    tags: Optional[List[str]] = Field(None, description="Task tags")
    project_id: Optional[str] = Field(None, description="Project ID")
    parent_task_id: Optional[str] = Field(None, description="Parent task ID")


class TaskResponse(BaseModel):
    """Response schema for a task."""
    
    id: str
    user_id: str
    title: str
    description: Optional[str]
    status: str
    priority: int
    estimated_duration: Optional[int]
    actual_duration: Optional[int]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]
    due_date: Optional[datetime]
    source: str
    source_ref: Optional[str]
    ownership_class: str
    parent_task_id: Optional[str]
    project_id: Optional[str]
    tags: List[str]
    metadata: Optional[dict]
    
    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """Response schema for task list."""
    
    tasks: List[TaskResponse]
    total: int
    limit: int
    offset: int
