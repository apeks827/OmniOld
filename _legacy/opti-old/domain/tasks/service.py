"""Service layer for task management."""
from typing import List, Optional

from opti.db.connection import Database
from opti.domain.tasks.models import Task, TaskCreate, TaskUpdate
from opti.domain.tasks.repository import TaskRepository
from opti.shared.errors import NotFoundError, ValidationError


class TaskService:
    """Service for task business logic."""
    
    def __init__(self, repository: TaskRepository):
        self.repository = repository
    
    async def create_task(self, user_id: str, task_data: TaskCreate) -> Task:
        """Create a new task."""
        # Validate parent task exists if specified
        if task_data.parent_task_id:
            parent = await self.repository.get_by_id(task_data.parent_task_id)
            if not parent:
                raise ValidationError(f"Родительская задача не найдена: {task_data.parent_task_id}")
            if parent.user_id != user_id:
                raise ValidationError("Родительская задача принадлежит другому пользователю")
        
        return await self.repository.create(task_data, user_id)
    
    async def get_task(self, task_id: str, user_id: str) -> Task:
        """Get a task by ID."""
        task = await self.repository.get_by_id(task_id)
        if not task:
            raise NotFoundError(f"Задача не найдена: {task_id}")
        
        if task.user_id != user_id:
            raise ValidationError("Задача принадлежит другому пользователю")
        
        return task
    
    async def list_tasks(
        self,
        user_id: str,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Task]:
        """List tasks for a user."""
        if limit > 1000:
            limit = 1000
        
        return await self.repository.list_by_user(
            user_id=user_id,
            status=status,
            limit=limit,
            offset=offset
        )
    
    async def update_task(self, task_id: str, user_id: str, updates: TaskUpdate) -> Task:
        """Update a task."""
        # Verify task exists and belongs to user
        existing = await self.get_task(task_id, user_id)
        
        # Validate parent task if being updated
        if updates.parent_task_id is not None:
            if updates.parent_task_id == task_id:
                raise ValidationError("Задача не может быть родителем самой себя")
            
            parent = await self.repository.get_by_id(updates.parent_task_id)
            if not parent:
                raise ValidationError(f"Родительская задача не найдена: {updates.parent_task_id}")
            if parent.user_id != user_id:
                raise ValidationError("Родительская задача принадлежит другому пользователю")
        
        # Validate status transitions
        if updates.status and updates.status != existing.status:
            self._validate_status_transition(existing.status, updates.status)
        
        updated = await self.repository.update(task_id, updates)
        if not updated:
            raise NotFoundError(f"Задача не найдена: {task_id}")
        
        return updated
    
    async def delete_task(self, task_id: str, user_id: str) -> None:
        """Delete a task."""
        # Verify task exists and belongs to user
        await self.get_task(task_id, user_id)
        
        deleted = await self.repository.delete(task_id)
        if not deleted:
            raise NotFoundError(f"Задача не найдена: {task_id}")
    
    async def complete_task(self, task_id: str, user_id: str) -> Task:
        """Mark a task as complete."""
        # Verify task exists and belongs to user
        existing = await self.get_task(task_id, user_id)
        
        # Validate can complete
        if existing.status == "completed":
            return existing  # Already completed, idempotent
        
        if existing.status == "cancelled":
            raise ValidationError("Нельзя завершить отменённую задачу")
        
        completed = await self.repository.complete(task_id)
        if not completed:
            raise NotFoundError(f"Задача не найдена: {task_id}")
        
        return completed
    
    def _validate_status_transition(self, from_status: str, to_status: str) -> None:
        """Validate status transition is allowed."""
        # Define allowed transitions
        allowed_transitions = {
            "captured": ["planned", "in_progress", "cancelled"],
            "planned": ["in_progress", "cancelled"],
            "in_progress": ["completed", "cancelled", "planned"],
            "completed": ["in_progress"],  # Allow reopening
            "cancelled": ["captured"],  # Allow reactivating
            "delegated": ["in_progress", "completed", "cancelled"]
        }
        
        if to_status not in allowed_transitions.get(from_status, []):
            raise ValidationError(
                f"Недопустимый переход статуса: {from_status} → {to_status}"
            )
