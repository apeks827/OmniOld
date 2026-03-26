"""Inbox repository (SQL only)."""

from datetime import datetime
from typing import Optional, List, Any
import uuid

import aiosqlite

from opti.domains.inbox.models import InboxItem, InboxItemStatus
from opti.core.errors import DatabaseError, NotFoundError


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO string."""
    return dt.isoformat() if dt else None


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    """Convert ISO string to datetime."""
    return datetime.fromisoformat(value) if value else None


class InboxRepository:
    """Repository for inbox data operations."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    def _row_to_inbox_item(self, row: Any) -> InboxItem:
        """Helper to convert database row to InboxItem model."""
        return InboxItem(
            id=row["id"],
            text=row["text"],
            source=row["source"],
            status=InboxItemStatus(row["status"]),
            task_draft_json=row["task_draft_json"],
            created_at=_from_iso(row["created_at"]),
            updated_at=_from_iso(row["updated_at"]),
            external_id=row["external_id"] if "external_id" in row.keys() else None,
            sync_status=row["sync_status"] if "sync_status" in row.keys() else "not_synced",
            last_sync_at=_from_iso(row["last_sync_at"]) if "last_sync_at" in row.keys() and row["last_sync_at"] else None,
            sync_error=row["sync_error"] if "sync_error" in row.keys() else None,
            sync_direction=row["sync_direction"] if "sync_direction" in row.keys() else "from_external",
        )

    async def create_item(
        self,
        text: str,
        source: str = "web_ui_capture",
        external_id: Optional[str] = None,
        sync_status: str = 'not_synced',
        last_sync_at: Optional[datetime] = None,
        sync_direction: str = 'from_external',
    ) -> InboxItem:
        """Create a new inbox item."""
        try:
            item_id = str(uuid.uuid4())
            now = _to_iso(datetime.now())
            
            query = """
                INSERT INTO inbox_items (
                    id, text, source, status, created_at, updated_at,
                    external_id, sync_status, last_sync_at, sync_error, sync_direction
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING id, text, source, status, task_draft_json, created_at, updated_at,
                          external_id, sync_status, last_sync_at, sync_error, sync_direction
            """
            params = [
                item_id,
                text.strip(),
                source,
                InboxItemStatus.CAPTURED.value,
                now,
                now,
                external_id,
                sync_status,
                _to_iso(last_sync_at),
                None,
                sync_direction,
            ]
            
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            
            return self._row_to_inbox_item(row)
        except Exception as e:
            raise DatabaseError(f"Failed to create inbox item: {e}")

    async def get_item_by_id(self, item_id: str) -> InboxItem:
        """Get inbox item by ID."""
        try:
            query = """
                SELECT id, text, source, status, task_draft_json, created_at, updated_at,
                       external_id, sync_status, last_sync_at, sync_error, sync_direction
                FROM inbox_items
                WHERE id = ?
            """
            cursor = await self.connection.execute(query, (item_id,))
            row = await cursor.fetchone()
            
            if not row:
                raise NotFoundError(f"Inbox item not found", {"item_id": item_id})
            
            return self._row_to_inbox_item(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to get inbox item: {e}", {"item_id": item_id})

    async def update_item(self, item_id: str, **kwargs) -> InboxItem:
        """Update inbox item fields."""
        try:
            updates = []
            params = []
            
            for field, value in kwargs.items():
                if value is not None:
                    updates.append(f"{field} = ?")
                    params.append(value)
            
            if not updates:
                return await self.get_item_by_id(item_id)
            
            updates.append("updated_at = ?")
            params.append(_to_iso(datetime.now()))
            params.append(item_id)
            
            query = f"""
                UPDATE inbox_items 
                SET {', '.join(updates)} 
                WHERE id = ?
                RETURNING id, text, source, status, task_draft_json, created_at, updated_at,
                          external_id, sync_status, last_sync_at, sync_error, sync_direction
            """
            
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            
            if not row:
                raise NotFoundError(f"Inbox item not found", {"item_id": item_id})
            
            return self._row_to_inbox_item(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update inbox item: {e}", {"item_id": item_id})

    async def list_items(
        self,
        status: Optional[InboxItemStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[InboxItem]:
        """Get list of inbox items with optional filtering. Excludes discarded items by default."""
        try:
            query = """
                SELECT id, text, source, status, task_draft_json, created_at, updated_at,
                       external_id, sync_status, last_sync_at, sync_error, sync_direction
                FROM inbox_items
            """
            params = []
            
            if status:
                query += " WHERE status = ?"
                params.append(status.value)
            else:
                # Exclude discarded items from default list
                query += " WHERE status != ?"
                params.append(InboxItemStatus.DISCARDED.value)
            
            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            cursor = await self.connection.execute(query, params)
            rows = await cursor.fetchall()
            
            return [self._row_to_inbox_item(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"Failed to list inbox items: {e}")

    async def count_items(self, status: Optional[InboxItemStatus] = None) -> int:
        """Count inbox items with optional filtering. Excludes discarded items by default."""
        try:
            query = "SELECT COUNT(*) FROM inbox_items"
            params = []
            
            if status:
                query += " WHERE status = ?"
                params.append(status.value)
            else:
                # Exclude discarded items from default count
                query += " WHERE status != ?"
                params.append(InboxItemStatus.DISCARDED.value)
            
            cursor = await self.connection.execute(query, params)
            result = await cursor.fetchone()
            return result[0]
        except Exception as e:
            raise DatabaseError(f"Failed to count inbox items: {e}")