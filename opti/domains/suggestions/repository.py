"""Suggestion domain repository (SQLite implementations)."""

import json
import uuid
from datetime import datetime, timezone
from typing import Optional, Tuple, Dict, Any

import aiosqlite

from opti.domains.suggestions.models import Suggestion, SuggestionType, SuggestionStatus, SuggestionPriority


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO string."""
    return dt.isoformat() if dt else None


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    """Convert ISO string to datetime."""
    return datetime.fromisoformat(value) if value else None


def _serialize_dict(data: Optional[Dict[str, Any]]) -> Optional[str]:
    """Serialize dictionary to JSON string."""
    if data is None:
        return None
    return json.dumps(data)


def _deserialize_dict(data: Optional[str]) -> Optional[Dict[str, Any]]:
    """Deserialize JSON string to dictionary."""
    if not data:
        return None
    try:
        return json.loads(data)
    except json.JSONDecodeError:
        return None


def _row_to_suggestion(row: Any) -> Suggestion:
    """Convert SQLite row to Suggestion model."""
    return Suggestion(
        id=row[0],
        type=SuggestionType(row[1]),
        title=row[2],
        description=row[3],
        priority=SuggestionPriority(row[4]),
        source_data=_deserialize_dict(row[5]),
        status=SuggestionStatus(row[6]),
        created_at=_from_iso(row[7]),
        updated_at=_from_iso(row[8]),
    )


class SuggestionRepository:
    """SQLite implementation of suggestion repository."""

    def __init__(self, connection: aiosqlite.Connection):
        self.connection = connection

    async def create(
        self,
        type: SuggestionType,
        title: str,
        description: Optional[str] = None,
        priority: SuggestionPriority = SuggestionPriority.MEDIUM,
        source_data: Optional[Dict[str, Any]] = None,
        status: SuggestionStatus = SuggestionStatus.PENDING,
    ) -> Suggestion:
        """Create a new suggestion."""
        suggestion_id = str(uuid.uuid4())
        now_str = _to_iso(datetime.now())
        
        query = """
            INSERT INTO suggestions (
                id, type, title, description, priority, source_data, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            RETURNING *
        """
        
        cursor = await self.connection.execute(
            query,
            (
                suggestion_id,
                type.value,
                title,
                description,
                priority.value,
                _serialize_dict(source_data),
                status.value,
                now_str,
                now_str,
            )
        )
        row = await cursor.fetchone()
        if not row:
            raise RuntimeError("Failed to create suggestion: No row returned")
        
        await self.connection.commit()
        return _row_to_suggestion(row)

    async def get_by_id(self, suggestion_id: str) -> Optional[Suggestion]:
        """Get suggestion by ID."""
        query = "SELECT * FROM suggestions WHERE id = ?"
        
        cursor = await self.connection.execute(query, (suggestion_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        return _row_to_suggestion(row)

    async def list_suggestions(
        self,
        status: Optional[SuggestionStatus] = None,
        type: Optional[SuggestionType] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[Suggestion], int]:
        """Get paginated list of suggestions, optionally filtered by status and type."""
        conditions = []
        params = []
        
        if status:
            conditions.append("status = ?")
            params.append(status.value)
            
        if type:
            conditions.append("type = ?")
            params.append(type.value)
            
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        count_query = f"SELECT COUNT(*) FROM suggestions {where_clause}"
        list_query = f"""
            SELECT * FROM suggestions 
            {where_clause}
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        """
        
        list_params = params + [limit, offset]
        
        # Get total count
        cursor = await self.connection.execute(count_query, params)
        count_row = await cursor.fetchone()
        total = count_row[0] if count_row else 0
            
        # Get data
        cursor = await self.connection.execute(list_query, list_params)
        rows = await cursor.fetchall()
        return [_row_to_suggestion(row) for row in rows], total

    async def update(
        self,
        suggestion_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[SuggestionPriority] = None,
        status: Optional[SuggestionStatus] = None,
    ) -> Optional[Suggestion]:
        """Update suggestion fields."""
        updates = []
        params = []
        
        if title is not None:
            updates.append("title = ?")
            params.append(title)
        if description is not None:
            updates.append("description = ?")
            params.append(description)
        if priority is not None:
            updates.append("priority = ?")
            params.append(priority.value)
        if status is not None:
            updates.append("status = ?")
            params.append(status.value)
            
        if not updates:
            return await self.get_by_id(suggestion_id)
            
        updates.append("updated_at = ?")
        params.append(_to_iso(datetime.now()))
        params.append(suggestion_id)
        
        query = f"""
            UPDATE suggestions 
            SET {", ".join(updates)}
            WHERE id = ?
            RETURNING *
        """
        
        cursor = await self.connection.execute(query, params)
        row = await cursor.fetchone()
        if not row:
            return None
            
        await self.connection.commit()
        return _row_to_suggestion(row)

    async def delete(self, suggestion_id: str) -> bool:
        """Delete suggestion by ID."""
        query = "DELETE FROM suggestions WHERE id = ?"
        
        cursor = await self.connection.execute(query, (suggestion_id,))
        deleted = cursor.rowcount > 0
        if deleted:
            await self.connection.commit()
        return deleted