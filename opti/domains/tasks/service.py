"""Task service (business rules only)."""

from typing import Optional, List

from opti.domains.tasks.models import Task, TaskStatus, TaskPriority
from opti.domains.tasks.repository import TaskRepository
from opti.core.errors import NotFoundError, ValidationError


class TaskService:
    """Service for task business logic."""

    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    async def get_tasks(
        self,
        status: Optional[TaskStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> tuple[List[Task], int]:
        """Get tasks and total count."""
        if limit < 1 or limit > 1000:
            raise ValidationError("Limit must be between 1 and 1000")
        if offset < 0:
            raise ValidationError("Offset cannot be negative")
            
        tasks = await self.repository.list_tasks(status, limit, offset)
        total = await self.repository.count_tasks(status)
        
        return tasks, total

    async def get_task(self, task_id: str) -> Task:
        """Get task by ID."""
        if not task_id:
            raise ValidationError("Task ID cannot be empty")
            
        return await self.repository.get_task_by_id(task_id)

    async def create_task(
        self,
        title: str,
        description: Optional[str] = None,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        due_date: Optional[datetime] = None
    ) -> Task:
        """Create a new task."""
        if not title or not title.strip():
            raise ValidationError("Title cannot be empty")
            
        # Set defaults if not provided
        status = status or TaskStatus.PENDING
        priority = priority or TaskPriority.MEDIUM
        
        return await self.repository.create_task(
            title=title.strip(),
            description=description.strip() if description else None,
            status=status,
            priority=priority,
            due_date=due_date
        )

    async def update_task(
        self,
        task_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        due_date: Optional[datetime] = None,
        completed_at: Optional[datetime] = None
    ) -> Task:
        """Update an existing task."""
        if not task_id:
            raise ValidationError("Task ID cannot be empty")
            
        # Ensure task exists
        task = await self.repository.get_task_by_id(task_id)
        
        updates = {}
        if title is not None:
            if not title.strip():
                raise ValidationError("Title cannot be empty")
            updates["title"] = title.strip()
            
        if description is not None:
            updates["description"] = description.strip() if description else None
            
        if status is not None:
            updates["status"] = status
            
            # Auto-set/clear completed_at based on status changes if not explicitly provided
            if completed_at is None:
                if status == TaskStatus.COMPLETED and task.status != TaskStatus.COMPLETED:
                    from datetime import datetime
                    updates["completed_at"] = datetime.now()
                elif status != TaskStatus.COMPLETED and task.status == TaskStatus.COMPLETED:
                    updates["completed_at"] = None
            
        if priority is not None:
            updates["priority"] = priority
            
        if due_date is not None:
            updates["due_date"] = due_date
            
        if completed_at is not None:
            updates["completed_at"] = completed_at

        if not updates:
            return task
            
        return await self.repository.update_task(task_id, **updates)

    async def complete_task(self, task_id: str) -> Task:
        """Mark task as completed."""
        if not task_id:
            raise ValidationError("Task ID cannot be empty")
            
        # Check if already completed
        task = await self.repository.get_task_by_id(task_id)
        if task.status == TaskStatus.COMPLETED:
            return task
            
        return await self.repository.complete_task(task_id)

    async def delete_task(self, task_id: str) -> None:
        """Delete task by ID."""
        if not task_id:
            raise ValidationError("Task ID cannot be empty")
            
        await self.repository.delete_task(task_id)
