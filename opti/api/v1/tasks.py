"""Tasks API router (HTTP only)."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status

from opti.api.deps import get_task_service
from opti.domains.tasks.models import Task, TaskStatus, TaskPriority
from opti.domains.tasks.schemas import (
    TaskCreate,
    TaskListResponse,
    TaskResponse,
    TaskUpdate,
    TaskStatusUpdate,
    ScoredTaskItem,
    ScoredTaskListResponse,
)
from opti.domains.tasks.service import TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _to_task_response(task: Task) -> TaskResponse:
    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        due_date=task.due_date,
        completed_at=task.completed_at,
        created_at=task.created_at,
        updated_at=task.updated_at,
        inbox_item_id=task.inbox_item_id,
        estimated_duration_minutes=task.estimated_duration_minutes,
        tags=task.tags,
    )


@router.get(
    "", 
    response_model=TaskListResponse,
    summary="List tasks",
    description="Retrieve a paginated list of tasks with optional filtering by status.",
    responses={
        200: {"description": "Successful task list response"},
        422: {"description": "Invalid query parameters"}
    }
)
async def list_tasks(
    status: Optional[TaskStatus] = Query(
        None, 
        description="Filter tasks by status",
        examples=["pending", "completed"]
    ),
    limit: int = Query(default=100, ge=1, le=1000, description="Page size limit (1-1000)"),
    offset: int = Query(default=0, ge=0, description="Page offset (0-based)"),
    service: TaskService = Depends(get_task_service),
) -> TaskListResponse:
    """Get paginated list of tasks."""
    tasks, total = await service.get_tasks(status=status, limit=limit, offset=offset)
    return TaskListResponse(
        tasks=[_to_task_response(task) for task in tasks],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "", 
    response_model=TaskResponse, 
    status_code=status.HTTP_201_CREATED,
    summary="Create task",
    description="Create a new task with the provided details.",
    responses={
        201: {"description": "Task created successfully"},
        422: {"description": "Invalid task data"}
    }
)
async def create_task(
    payload: TaskCreate,
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    """Create a new task."""
    task = await service.create_task(
        title=payload.title,
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        due_date=payload.due_date,
        estimated_duration_minutes=payload.estimated_duration_minutes,
        tags=payload.tags,
    )
    return _to_task_response(task)


@router.get(
    "/scored",
    response_model=ScoredTaskListResponse,
    summary="List scored pending tasks",
    description="Retrieve pending tasks with computed scheduling scores, sorted by score descending.",
    responses={
        200: {"description": "Successful scored task list response"},
        422: {"description": "Invalid query parameters"}
    }
)
async def list_scored_tasks(
    limit: int = Query(default=100, ge=1, le=1000, description="Maximum number of pending tasks to score"),
    service: TaskService = Depends(get_task_service),
) -> ScoredTaskListResponse:
    """Get pending tasks with scheduling scores."""
    scored = await service.get_pending_tasks_scored(limit=limit)
    return ScoredTaskListResponse(
        tasks=[
            ScoredTaskItem(
                task=_to_task_response(task),
                scheduling_score=score,
            )
            for task, score in scored
        ],
        total=len(scored),
    )


@router.get(
    "/{task_id}", 
    response_model=TaskResponse,
    summary="Get task",
    description="Retrieve a specific task by ID.",
    responses={
        200: {"description": "Task found"},
        404: {"description": "Task not found"}
    }
)
async def get_task(
    task_id: str,
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    """Get task by ID."""
    task = await service.get_task(task_id)
    return _to_task_response(task)


@router.patch(
    "/{task_id}", 
    response_model=TaskResponse,
    summary="Update task",
    description="Update specific fields of a task.",
    responses={
        200: {"description": "Task updated successfully"},
        404: {"description": "Task not found"},
        422: {"description": "Invalid update data"}
    }
)
async def update_task(
    task_id: str,
    payload: TaskUpdate,
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    """Update task fields."""
    task = await service.update_task(
        task_id=task_id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        due_date=payload.due_date,
        estimated_duration_minutes=payload.estimated_duration_minutes,
        tags=payload.tags,
        completed_at=payload.completed_at,
    )
    return _to_task_response(task)


@router.post(
    "/{task_id}/complete", 
    response_model=TaskResponse,
    summary="Complete task",
    description="Mark a task as completed with current timestamp.",
    responses={
        200: {"description": "Task completed successfully"},
        404: {"description": "Task not found"}
    }
)
async def complete_task(
    task_id: str,
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    """Mark task as completed."""
    task = await service.complete_task(task_id)
    return _to_task_response(task)


@router.delete(
    "/{task_id}", 
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete task",
    description="Permanently delete a task by ID.",
    responses={
        204: {"description": "Task deleted successfully"},
        404: {"description": "Task not found"}
    }
)
async def delete_task(
    task_id: str,
    service: TaskService = Depends(get_task_service),
) -> Response:
    """Delete task by ID."""
    await service.delete_task(task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/{task_id}/status",
    response_model=TaskResponse,
    summary="Update task status",
    description="Update the status of a task (for Kanban drag-and-drop).",
    responses={
        200: {"description": "Task status updated successfully"},
        404: {"description": "Task not found"},
        422: {"description": "Invalid status data"}
    }
)
async def update_task_status(
    task_id: str,
    payload: TaskStatusUpdate,
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    """Update task status."""
    task = await service.update_task_status(
        task_id=task_id,
        status=payload.status,
    )
    return _to_task_response(task)