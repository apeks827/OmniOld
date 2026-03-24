"""Task API router."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException

from opti.api.deps import get_db
from opti.api.schemas.tasks import TaskCreateRequest, TaskUpdateRequest, TaskResponse
from opti.db.connection import Database
from opti.domain.tasks import TaskService
from opti.domain.tasks.repository import TaskRepository
from opti.domain.tasks.models import TaskCreate, TaskUpdate

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


@router.post("/", response_model=TaskResponse)
async def create_task(
    request: TaskCreateRequest,
    db: Database = Depends(get_db)
) -> TaskResponse:
    """Create a new task."""
    try:
        repository = TaskRepository(db)
        service = TaskService(repository)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth
        
        # Convert API schema to domain model
        task_data = TaskCreate(**request.model_dump())
        task = await service.create_task(user_id, task_data)
        return TaskResponse.model_validate(task)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    db: Database = Depends(get_db)
) -> TaskResponse:
    """Get a task by ID."""
    try:
        repository = TaskRepository(db)
        service = TaskService(repository)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth
        
        task = await service.get_task(task_id, user_id)
        return TaskResponse.model_validate(task)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/", response_model=List[TaskResponse])
async def list_tasks(
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Database = Depends(get_db)
) -> List[TaskResponse]:
    """List tasks for the authenticated user."""
    try:
        repository = TaskRepository(db)
        service = TaskService(repository)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth
        
        tasks = await service.list_tasks(user_id, status, limit, offset)
        return [TaskResponse.model_validate(task) for task in tasks]
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    request: TaskUpdateRequest,
    db: Database = Depends(get_db)
) -> TaskResponse:
    """Update a task."""
    try:
        repository = TaskRepository(db)
        service = TaskService(repository)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth
        
        # Convert API schema to domain model
        updates = TaskUpdate(**request.model_dump(exclude_unset=True))
        task = await service.update_task(task_id, user_id, updates)
        return TaskResponse.model_validate(task)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{task_id}")
async def delete_task(
    task_id: str,
    db: Database = Depends(get_db)
) -> dict:
    """Delete a task."""
    try:
        repository = TaskRepository(db)
        service = TaskService(repository)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth
        
        await service.delete_task(task_id, user_id)
        return {"message": "Task deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(
    task_id: str,
    db: Database = Depends(get_db)
) -> TaskResponse:
    """Mark a task as complete."""
    try:
        repository = TaskRepository(db)
        service = TaskService(repository)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth
        
        task = await service.complete_task(task_id, user_id)
        return TaskResponse.model_validate(task)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
