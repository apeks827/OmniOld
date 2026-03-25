"""Task repository (SQL only)."""

from datetime import datetime
from typing import Optional, List, Any
import uuid

import aiosqlite

from opti.domains.tasks.models import Task, TaskStatus, TaskPriority
from opti.core.errors import DatabaseError, NotFoundError


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO string."""
    return dt.isoformat() if dt else None


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    """Convert ISO string to datetime."""
    return datetime.fromisoformat(value) if value else None


class TaskRepository:
    """Repository for task data operations."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    @staticmethod
    def _row_value(row: Any, key: str) -> Any:
        """Read row value while tolerating legacy test fixtures missing optional columns."""
        try:
            return row[key]
        except (KeyError, IndexError, TypeError):
            if hasattr(row, "get"):
                return row.get(key)
            return None

    def _row_to_task(self, row: Any) -> Task:
        """Helper to convert database row to Task model."""
        return Task(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            status=TaskStatus(row["status"]),
            priority=TaskPriority(row["priority"]),
            due_date=_from_iso(row["due_date"]),
            completed_at=_from_iso(row["completed_at"]),
            created_at=_from_iso(row["created_at"]),
            updated_at=_from_iso(row["updated_at"]),
            inbox_item_id=self._row_value(row, "inbox_item_id"),
            estimated_duration_minutes=self._row_value(row, "estimated_duration_minutes"),
        )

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
                       completed_at, created_at, updated_at, inbox_item_id,
                       estimated_duration_minutes
                FROM tasks
            """
            params = []

            if status:
                query += " WHERE status = ?"
                params.append(status.value)

            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, params + [limit, offset])
            rows = await cursor.fetchall()

            return [self._row_to_task(row) for row in rows]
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
                       completed_at, created_at, updated_at, inbox_item_id,
                       estimated_duration_minutes
                FROM tasks
                WHERE id = ?
            """
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, (task_id,))
            row = await cursor.fetchone()

            if not row:
                raise NotFoundError("Task not found", {"task_id": task_id})

            return self._row_to_task(row)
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
        due_date: Optional[datetime] = None,
        inbox_item_id: Optional[str] = None,
        estimated_duration_minutes: Optional[int] = None,
        commit: bool = True,
    ) -> Task:
        """Create a new task."""
        try:
            task_id = str(uuid.uuid4())
            now = _to_iso(datetime.now())

            query = """
                INSERT INTO tasks (
                    id, title, description, status, priority, due_date,
                    created_at, updated_at, inbox_item_id, estimated_duration_minutes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING id, title, description, status, priority, due_date,
                          completed_at, created_at, updated_at, inbox_item_id,
                          estimated_duration_minutes
            """
            params = [
                task_id,
                title,
                description,
                status.value,
                priority.value,
                _to_iso(due_date),
                now,
                now,
                inbox_item_id,
                estimated_duration_minutes,
            ]

            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            if commit:
                await self.connection.commit()

            return self._row_to_task(row)
        except Exception as e:
            raise DatabaseError(f"Failed to create task: {e}")

    async def update_task(self, task_id: str, **kwargs) -> Task:
        """Update task fields."""
        try:
            updates = []
            params = []

            for field, value in kwargs.items():
                if value is not None:
                    if field in ["due_date", "completed_at"] and isinstance(value, datetime):
                        updates.append(f"{field} = ?")
                        params.append(_to_iso(value))
                    elif field in ["status", "priority"]:
                        updates.append(f"{field} = ?")
                        params.append(value.value)
                    else:
                        updates.append(f"{field} = ?")
                        params.append(value)

            if not updates:
                return await self.get_task_by_id(task_id)

            updates.append("updated_at = ?")
            params.append(_to_iso(datetime.now()))
            params.append(task_id)

            query = f"""
                UPDATE tasks
                SET {', '.join(updates)}
                WHERE id = ?
                RETURNING id, title, description, status, priority, due_date,
                          completed_at, created_at, updated_at, inbox_item_id,
                          estimated_duration_minutes
            """

            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()

            if not row:
                raise NotFoundError("Task not found", {"task_id": task_id})

            return self._row_to_task(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update task: {e}", {"task_id": task_id})

    async def complete_task(self, task_id: str) -> Task:
        """Mark task as completed."""
        try:
            now = _to_iso(datetime.now())
            query = """
                UPDATE tasks
                SET status = ?, completed_at = ?, updated_at = ?
                WHERE id = ?
                RETURNING id, title, description, status, priority, due_date,
                          completed_at, created_at, updated_at, inbox_item_id,
                          estimated_duration_minutes
            """
            params = [TaskStatus.COMPLETED.value, now, now, task_id]

            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()

            if not row:
                raise NotFoundError("Task not found", {"task_id": task_id})

            return self._row_to_task(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to complete task: {e}", {"task_id": task_id})

    async def delete_task(self, task_id: str) -> None:
        """Delete task by ID."""
        try:
            query = "DELETE FROM tasks WHERE id = ?"
            cursor = await self.connection.execute(query, (task_id,))
            await self.connection.commit()

            if cursor.rowcount == 0:
                raise NotFoundError("Task not found", {"task_id": task_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to delete task: {e}", {"task_id": task_id})
