"""Task service (business rules only)."""

from datetime import datetime
from typing import Optional, List, Tuple

from opti.domains.tasks.models import Task, TaskStatus, TaskPriority
from opti.domains.tasks.repository import TaskRepository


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
        tasks = await self.repository.list_tasks(status, limit, offset)
        total = await self.repository.count_tasks(status)
        return tasks, total

    async def get_task(self, task_id: str) -> Task:
        """Get task by ID."""
        return await self.repository.get_task_by_id(task_id)

    async def create_task(
        self,
        title: str,
        description: Optional[str] = None,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        due_date: Optional[datetime] = None,
        inbox_item_id: Optional[str] = None,
        estimated_duration_minutes: Optional[int] = None,
        tags: Optional[List[str]] = None,
        commit: bool = True,
    ) -> Task:
        """Create a new task."""
        status = status or TaskStatus.PENDING
        priority = priority or TaskPriority.MEDIUM

        result = await self.repository.create_task(
            title=title.strip(),
            description=description.strip() if description else None,
            status=status,
            priority=priority,
            due_date=due_date,
            inbox_item_id=inbox_item_id,
            estimated_duration_minutes=estimated_duration_minutes,
            tags=tags,
            commit=commit,
        )
        return result

    async def update_task(
        self,
        task_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        due_date: Optional[datetime] = None,
        estimated_duration_minutes: Optional[int] = None,
        tags: Optional[List[str]] = None,
        completed_at: Optional[datetime] = None
    ) -> Task:
        """Update an existing task."""
        task = await self.repository.get_task_by_id(task_id)

        updates = {}
        if title is not None:
            updates["title"] = title.strip()

        if description is not None:
            updates["description"] = description.strip() if description else None

        if status is not None:
            updates["status"] = status
            if completed_at is None:
                if status == TaskStatus.COMPLETED and task.status != TaskStatus.COMPLETED:
                    updates["completed_at"] = datetime.now()
                elif status != TaskStatus.COMPLETED and task.status == TaskStatus.COMPLETED:
                    updates["completed_at"] = None

        if priority is not None:
            updates["priority"] = priority

        if due_date is not None:
            updates["due_date"] = due_date

        if estimated_duration_minutes is not None:
            updates["estimated_duration_minutes"] = estimated_duration_minutes

        if tags is not None:
            updates["tags"] = tags

        if completed_at is not None:
            updates["completed_at"] = completed_at

        if not updates:
            return task

        return await self.repository.update_task(task_id, **updates)

    async def complete_task(self, task_id: str) -> Task:
        """Mark task as completed."""
        task = await self.repository.get_task_by_id(task_id)
        if task.status == TaskStatus.COMPLETED:
            return task
        return await self.repository.complete_task(task_id)

    async def update_task_status(self, task_id: str, status: TaskStatus) -> Task:
        """Update task status (for Kanban drag-and-drop)."""
        task = await self.repository.get_task_by_id(task_id)

        updates = {"status": status}
        if status == TaskStatus.COMPLETED and task.status != TaskStatus.COMPLETED:
            updates["completed_at"] = datetime.now()
        elif status != TaskStatus.COMPLETED and task.status == TaskStatus.COMPLETED:
            updates["completed_at"] = None

        return await self.repository.update_task(task_id, **updates)

    async def delete_task(self, task_id: str) -> None:
        """Delete task by ID."""
        await self.repository.delete_task(task_id)

    async def get_pending_tasks_scored(
        self,
        limit: int = 100,
        now: Optional[datetime] = None
    ) -> List[Tuple[Task, int]]:
        """
        Get pending tasks with scheduling scores, sorted by score descending.

        Important:
        - Fetches the full pending set first, then scores and sorts in memory.
        - This avoids bias from repository default ordering (`created_at DESC`) before scoring.
        - For current personal-scale usage, scoring the full pending set is acceptable.
        
        Args:
            limit: Maximum number of tasks to return after scoring
            now: Current time for scoring (defaults to datetime.now())
        
        Returns:
            List of (task, score) tuples, highest score first
        """
        from opti.domains.tasks.scoring import calculate_scheduling_score

        total_pending = await self.repository.count_tasks(TaskStatus.PENDING)
        tasks = await self.repository.list_tasks(
            status=TaskStatus.PENDING,
            limit=max(limit, total_pending),
        )

        scored = [
            (task, calculate_scheduling_score(task, now))
            for task in tasks
        ]

        # Sort by score descending, then by due date presence and creation time for stable ordering.
        scored.sort(
            key=lambda item: (
                item[1],
                item[0].due_date is not None,
                item[0].due_date or datetime.max,
                item[0].created_at,
            ),
            reverse=True,
        )

        return scored[:limit]
