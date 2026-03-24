"""Task repository (SQL only)."""

from datetime import datetime
from typing import Optional, List
import uuid

import aiosqlite

from opti.domains.tasks.models import Task, TaskStatus, TaskPriority
from opti.core.errors import DatabaseError, NotFoundError


class TaskRepository:
    """Repository for task data operations."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    async def list_tasks(
        self,
        status: Optional[TaskStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Task]:
        """Get list of tasks with optional filtering."""
        try:
            query = """
                SELECT id, title, description, status, priority, due_date, 
                       completed_at, created_at, updated_at
                FROM tasks
            """
            params = []
            
            if status:
                query += " WHERE status = ?"
                params.append(status.value)
            
            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            cursor = await self.connection.execute(query, params)
            rows = await cursor.fetchall()
            
            tasks = []
            for row in rows:
                task = Task(
                    id=row["id"],
                    title=row["title"],
                    description=row["description"],
                    status=TaskStatus(row["status"]),
                    priority=TaskPriority(row["priority"]),
                    due_date=datetime.fromisoformat(row["due_date"]) if row["due_date"] else None,
                    completed_at=datetime.fromisoformat(row["completed_at"]) if row["completed_at"] else None,
                    created_at=datetime.fromisoformat(row["created_at"]),
                    updated_at=datetime.fromisoformat(row["updated_at"])
                )
                tasks.append(task)
            
            return tasks
        except Exception as e:
            raise DatabaseError(f"Failed to list tasks: {e}")

    async def count_tasks(self, status: Optional[TaskStatus] = None) -> int:
        """Count tasks with optional filtering."""
        try:
            query = "SELECT COUNT(*) FROM tasks"
            params = []
            
            if status:
                query += " WHERE status = ?"
                params.append(status.value)
            
            cursor = await self.connection.execute(query, params)
            result = await cursor.fetchone()
            return result[0]
        except Exception as e:
            raise DatabaseError(f"Failed to count tasks: {e}")

    async def get_task_by_id(self, task_id: str) -> Task:
        """Get task by ID."""
        try:
            query = """
                SELECT id, title, description, status, priority, due_date, 
                       completed_at, created_at, updated_at
                FROM tasks
                WHERE id = ?
            """
            cursor = await self.connection.execute(query, (task_id,))
            row = await cursor.fetchone()
            
            if not row:
                raise NotFoundError(f"Task not found", {"task_id": task_id})
            
            return Task(
                id=row["id"],
                title=row["title"],
                description=row["description"],
                status=TaskStatus(row["status"]),
                priority=TaskPriority(row["priority"]),
                due_date=datetime.fromisoformat(row["due_date"]) if row["due_date"] else None,
                completed_at=datetime.fromisoformat(row["completed_at"]) if row["completed_at"] else None,
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"])
            )
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to get task: {e}", {"task_id": task_id})

    async def create_task(
        self,
        title: str,
        description: Optional[str] = None,
        status: TaskStatus = TaskStatus.PENDING,
        priority: TaskPriority = TaskPriority.MEDIUM,
        due_date: Optional[datetime] = None
    ) -> Task:
        """Create a new task."""
        try:
            task_id = str(uuid.uuid4())
            now = datetime.now().isoformat()
            
            query = """
                INSERT INTO tasks (id, title, description, status, priority, due_date, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = [
                task_id,
                title,
                description,
                status.value,
                priority.value,
                due_date.isoformat() if due_date else None,
                now,
                now
            ]
            
            await self.connection.execute(query, params)
            await self.connection.commit()
            
            return await self.get_task_by_id(task_id)
        except Exception as e:
            raise DatabaseError(f"Failed to create task: {e}")

    async def update_task(self, task_id: str, **kwargs) -> Task:
        """Update task fields."""
        try:
            # Check if task exists
            await self.get_task_by_id(task_id)
            
            updates = []
            params = []
            
            for field, value in kwargs.items():
                if value is not None:
                    if field in ["due_date", "completed_at"] and isinstance(value, datetime):
                        updates.append(f"{field} = ?")
                        params.append(value.isoformat())
                    elif field in ["status", "priority"]:
                        updates.append(f"{field} = ?")
                        params.append(value.value)
                    else:
                        updates.append(f"{field} = ?")
                        params.append(value)
            
            if not updates:
                return await self.get_task_by_id(task_id)
            
            updates.append("updated_at = ?")
            params.append(datetime.now().isoformat())
            params.append(task_id)
            
            query = f"UPDATE tasks SET {', '.join(updates)} WHERE id = ?"
            await self.connection.execute(query, params)
            await self.connection.commit()
            
            return await self.get_task_by_id(task_id)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update task: {e}", {"task_id": task_id})

    async def complete_task(self, task_id: str) -> Task:
        """Mark task as completed."""
        try:
            now = datetime.now().isoformat()
            query = """
                UPDATE tasks 
                SET status = ?, completed_at = ?, updated_at = ?
                WHERE id = ?
            """
            params = [TaskStatus.COMPLETED.value, now, now, task_id]
            
            await self.connection.execute(query, params)
            await self.connection.commit()
            
            return await self.get_task_by_id(task_id)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to complete task: {e}", {"task_id": task_id})

    async def delete_task(self, task_id: str) -> None:
        """Delete task by ID."""
        try:
            # Check if task exists
            await self.get_task_by_id(task_id)
            
            query = "DELETE FROM tasks WHERE id = ?"
            await self.connection.execute(query, (task_id,))
            await self.connection.commit()
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to delete task: {e}", {"task_id": task_id})