"""Repository layer for task data access."""
import json
from datetime import datetime, timezone
from typing import List, Optional

from opti.db.connection import Database
from opti.domain.tasks.models import Task, TaskCreate, TaskUpdate


class TaskRepository:
    """Repository for task data operations."""
    
    def __init__(self, db: Database):
        self.db = db
    
    async def create(self, task_data: TaskCreate, user_id: str) -> Task:
        """Create a new task."""
        from uuid import uuid4
        from datetime import datetime, timezone
        
        task = Task(
            id=str(uuid4()),
            user_id=user_id,
            title=task_data.title,
            description=task_data.description,
            status="captured",  # Default status
            priority=task_data.priority,
            estimated_duration=task_data.estimated_duration,
            actual_duration=None,  # Not set initially
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            completed_at=None,  # Not completed yet
            due_date=task_data.due_date,
            source=task_data.source,
            source_ref=None,  # Not set initially
            ownership_class="user_direct",  # Default ownership
            parent_task_id=task_data.parent_task_id,
            project_id=task_data.project_id,
            tags=task_data.tags,
            metadata=None  # Not set initially
        )
        
        async with self.db.transaction() as conn:
            await conn.execute(
                """
                INSERT INTO tasks (
                    id, user_id, title, description, status, priority, 
                    estimated_duration, actual_duration, created_at, updated_at, 
                    completed_at, due_date, source, source_ref, ownership_class,
                    parent_task_id, project_id, tags, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task.id, task.user_id, task.title, task.description, task.status,
                    task.priority, task.estimated_duration, task.actual_duration,
                    task.created_at.isoformat(), task.updated_at.isoformat(),
                    task.completed_at.isoformat() if task.completed_at else None,
                    task.due_date.isoformat() if task.due_date else None,
                    task.source, task.source_ref, task.ownership_class,
                    task.parent_task_id, task.project_id,
                    json.dumps(task.tags) if task.tags else None,
                    json.dumps(task.metadata) if task.metadata else None
                )
            )
        
        return task
    
    async def get_by_id(self, task_id: str) -> Optional[Task]:
        """Get a task by its ID."""
        async with self.db.get_connection() as conn:
            cursor = await conn.execute(
                """
                SELECT id, user_id, title, description, status, priority,
                       estimated_duration, actual_duration, created_at, updated_at,
                       completed_at, due_date, source, source_ref, ownership_class,
                       parent_task_id, project_id, tags, metadata
                FROM tasks
                WHERE id = ?
                """,
                (task_id,)
            )
            row = await cursor.fetchone()
            
            if not row:
                return None
            
            return self._row_to_task(row)
    
    async def list_by_user(
        self, 
        user_id: str, 
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Task]:
        """List tasks for a user with optional filters."""
        query = """
            SELECT id, user_id, title, description, status, priority,
                   estimated_duration, actual_duration, created_at, updated_at,
                   completed_at, due_date, source, source_ref, ownership_class,
                   parent_task_id, project_id, tags, metadata
            FROM tasks
            WHERE user_id = ?
        """
        params = [user_id]
        
        if status:
            query += " AND status = ?"
            params.append(status)
        
        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        async with self.db.get_connection() as conn:
            cursor = await conn.execute(query, params)
            rows = await cursor.fetchall()
            
            return [self._row_to_task(row) for row in rows]
    
    async def update(self, task_id: str, updates: TaskUpdate) -> Optional[Task]:
        """Update a task."""
        # Get existing task first
        existing_task = await self.get_by_id(task_id)
        if not existing_task:
            return None
        
        # Prepare update data
        update_data = updates.model_dump(exclude_unset=True)
        if not update_data:
            return existing_task
        
        # Add updated_at timestamp
        update_data["updated_at"] = datetime.now(timezone.utc)
        
        # Handle special fields
        set_clauses = []
        values = []
        
        for field, value in update_data.items():
            if field in ["tags", "metadata"] and value is not None:
                set_clauses.append(f"{field} = ?")
                values.append(json.dumps(value))
            elif field in ["completed_at", "due_date", "created_at", "updated_at"] and value is not None:
                set_clauses.append(f"{field} = ?")
                values.append(value.isoformat())
            elif field in ["completed_at", "due_date"] and value is None:
                set_clauses.append(f"{field} = ?")
                values.append(None)
            elif field not in ["tags", "metadata", "completed_at", "due_date", "created_at", "updated_at"]:
                set_clauses.append(f"{field} = ?")
                values.append(value)
        
        if not set_clauses:
            return existing_task
        
        values.append(task_id)
        
        async with self.db.transaction() as conn:
            await conn.execute(
                f"""
                UPDATE tasks
                SET {", ".join(set_clauses)}
                WHERE id = ?
                """,
                values
            )
        
        return await self.get_by_id(task_id)
    
    async def delete(self, task_id: str) -> bool:
        """Delete a task."""
        async with self.db.transaction() as conn:
            cursor = await conn.execute(
                "DELETE FROM tasks WHERE id = ?",
                (task_id,)
            )
            return cursor.rowcount > 0
    
    async def complete(self, task_id: str) -> Optional[Task]:
        """Mark a task as complete."""
        completed_at = datetime.now(timezone.utc)
        updates = TaskUpdate(
            status="completed",
            completed_at=completed_at
        )
        return await self.update(task_id, updates)
    
    def _row_to_task(self, row) -> Task:
        """Convert a database row to a Task model."""
        (
            id, user_id, title, description, status, priority,
            estimated_duration, actual_duration, created_at_str, updated_at_str,
            completed_at_str, due_date_str, source, source_ref, ownership_class,
            parent_task_id, project_id, tags_str, metadata_str
        ) = row
        
        return Task(
            id=id,
            user_id=user_id,
            title=title,
            description=description,
            status=status,
            priority=priority,
            estimated_duration=estimated_duration,
            actual_duration=actual_duration,
            created_at=datetime.fromisoformat(created_at_str),
            updated_at=datetime.fromisoformat(updated_at_str),
            completed_at=datetime.fromisoformat(completed_at_str) if completed_at_str else None,
            due_date=datetime.fromisoformat(due_date_str) if due_date_str else None,
            source=source,
            source_ref=source_ref,
            ownership_class=ownership_class,
            parent_task_id=parent_task_id,
            project_id=project_id,
            tags=json.loads(tags_str) if tags_str else [],
            metadata=json.loads(metadata_str) if metadata_str else None
        )