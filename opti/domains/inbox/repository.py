"""Inbox repository (SQL only)."""

import uuid
from datetime import date, datetime, time, timedelta
from typing import Any, List, Optional

import aiosqlite

from opti.core.errors import ConflictError, DatabaseError, NotFoundError
from opti.domains.inbox.models import InboxItem, InboxItemStatus

INBOX_ITEM_COLUMNS = """
    id, text, source, status, task_draft_json, created_at, updated_at,
    external_id, sync_status, last_sync_at, sync_error, sync_direction,
    operator_source_ref, operator_idempotency_key, operator_actor_json
"""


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
            sync_status=(
                row["sync_status"] if "sync_status" in row.keys() else "not_synced"
            ),
            last_sync_at=(
                _from_iso(row["last_sync_at"])
                if "last_sync_at" in row.keys() and row["last_sync_at"]
                else None
            ),
            sync_error=row["sync_error"] if "sync_error" in row.keys() else None,
            sync_direction=(
                row["sync_direction"]
                if "sync_direction" in row.keys()
                else "from_external"
            ),
            operator_source_ref=(
                row["operator_source_ref"]
                if "operator_source_ref" in row.keys()
                else None
            ),
            operator_idempotency_key=(
                row["operator_idempotency_key"]
                if "operator_idempotency_key" in row.keys()
                else None
            ),
            operator_actor_json=(
                row["operator_actor_json"]
                if "operator_actor_json" in row.keys()
                else None
            ),
        )

    async def create_item(
        self,
        text: str,
        source: str = "web_ui_capture",
        external_id: Optional[str] = None,
        sync_status: str = 'not_synced',
        last_sync_at: Optional[datetime] = None,
        sync_direction: str = 'from_external',
        operator_source_ref: Optional[str] = None,
        operator_idempotency_key: Optional[str] = None,
        operator_actor_json: Optional[str] = None,
    ) -> InboxItem:
        """Create a new inbox item."""
        try:
            item_id = str(uuid.uuid4())
            now = _to_iso(datetime.now())

            query = f"""
                INSERT INTO inbox_items (
                    id, text, source, status, created_at, updated_at,
                    external_id, sync_status, last_sync_at, sync_error, sync_direction,
                    operator_source_ref, operator_idempotency_key, operator_actor_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING {INBOX_ITEM_COLUMNS}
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
                operator_source_ref,
                operator_idempotency_key,
                operator_actor_json,
            ]

            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await cursor.close()
            await self.connection.commit()

            return self._row_to_inbox_item(row)
        except aiosqlite.IntegrityError as e:
            raise ConflictError(
                "Inbox item already exists for operator idempotency metadata",
                {"error": str(e)},
            )
        except Exception as e:
            raise DatabaseError(f"Failed to create inbox item: {e}")

    async def get_item_by_id(self, item_id: str) -> InboxItem:
        """Get inbox item by ID."""
        try:
            query = f"""
                SELECT {INBOX_ITEM_COLUMNS}
                FROM inbox_items
                WHERE id = ?
            """
            cursor = await self.connection.execute(query, (item_id,))
            row = await cursor.fetchone()

            if not row:
                raise NotFoundError("Inbox item not found", {"item_id": item_id})

            return self._row_to_inbox_item(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to get inbox item: {e}", {"item_id": item_id})

    async def get_operator_item(
        self,
        *,
        source: str,
        source_ref: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Optional[InboxItem]:
        """Get existing operator item by dedicated idempotency metadata."""
        try:
            conditions = ["source = ?"]
            params: list[Any] = [source]

            identity_conditions = []
            if source_ref:
                identity_conditions.append("operator_source_ref = ?")
                params.append(source_ref)
            if idempotency_key:
                identity_conditions.append("operator_idempotency_key = ?")
                params.append(idempotency_key)

            if not identity_conditions:
                return None

            query = f"""
                SELECT {INBOX_ITEM_COLUMNS}
                FROM inbox_items
                WHERE {' AND '.join(conditions)}
                  AND ({' OR '.join(identity_conditions)})
                ORDER BY created_at ASC
                LIMIT 1
            """
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            return self._row_to_inbox_item(row) if row else None
        except Exception as e:
            raise DatabaseError(f"Failed to get operator inbox item: {e}")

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
                RETURNING {INBOX_ITEM_COLUMNS}
            """

            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await cursor.close()
            await self.connection.commit()

            if not row:
                raise NotFoundError("Inbox item not found", {"item_id": item_id})

            return self._row_to_inbox_item(row)
        except aiosqlite.IntegrityError as e:
            raise ConflictError(
                "Inbox item update violated operator idempotency metadata uniqueness",
                {"item_id": item_id, "error": str(e)},
            )
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update inbox item: {e}", {"item_id": item_id})

    def _build_list_conditions(
        self,
        status: Optional[InboxItemStatus] = None,
        operator_only: bool = False,
    ) -> tuple[list[str], list[Any]]:
        conditions: list[str] = []
        params: list[Any] = []

        if status:
            conditions.append("status = ?")
            params.append(status.value)
        else:
            conditions.append("status != ?")
            params.append(InboxItemStatus.DISCARDED.value)

        if operator_only:
            conditions.append("source LIKE ?")
            params.append("operator:%")

        return conditions, params

    async def list_items(
        self,
        status: Optional[InboxItemStatus] = None,
        limit: int = 100,
        offset: int = 0,
        operator_only: bool = False,
    ) -> List[InboxItem]:
        """Get list of inbox items with optional filtering. Excludes discarded items by default."""
        try:
            query = f"""
                SELECT {INBOX_ITEM_COLUMNS}
                FROM inbox_items
            """
            conditions, params = self._build_list_conditions(
                status=status,
                operator_only=operator_only,
            )

            if conditions:
                query += f" WHERE {' AND '.join(conditions)}"

            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor = await self.connection.execute(query, params)
            rows = await cursor.fetchall()

            return [self._row_to_inbox_item(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"Failed to list inbox items: {e}")

    async def count_items(
        self,
        status: Optional[InboxItemStatus] = None,
        operator_only: bool = False,
    ) -> int:
        """Count inbox items with optional filtering. Excludes discarded items by default."""
        try:
            query = "SELECT COUNT(*) FROM inbox_items"
            conditions, params = self._build_list_conditions(
                status=status,
                operator_only=operator_only,
            )

            if conditions:
                query += f" WHERE {' AND '.join(conditions)}"

            cursor = await self.connection.execute(query, params)
            result = await cursor.fetchone()
            return result[0]
        except Exception as e:
            raise DatabaseError(f"Failed to count inbox items: {e}")

    async def count_operator_items_for_day(self, target_date: date) -> int:
        """Count non-discarded operator-origin inbox items for a specific day."""
        try:
            day_start = datetime.combine(target_date, time.min)
            day_end = datetime.combine(target_date + timedelta(days=1), time.min)
            cursor = await self.connection.execute(
                """
                SELECT COUNT(*)
                FROM inbox_items
                WHERE status != ?
                  AND source LIKE ?
                  AND created_at >= ?
                  AND created_at < ?
                """,
                (
                    InboxItemStatus.DISCARDED.value,
                    "operator:%",
                    day_start.isoformat(),
                    day_end.isoformat(),
                ),
            )
            result = await cursor.fetchone()
            return result[0]
        except Exception as e:
            raise DatabaseError(f"Failed to count operator inbox items for day: {e}")

    async def list_operator_items(
        self,
        status: Optional[InboxItemStatus] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[InboxItem]:
        """List operator-origin inbox items only."""
        return await self.list_items(status=status, limit=limit, offset=offset, operator_only=True)

    async def count_operator_items(self, status: Optional[InboxItemStatus] = None) -> int:
        """Count operator-origin inbox items only."""
        return await self.count_items(status=status, operator_only=True)
