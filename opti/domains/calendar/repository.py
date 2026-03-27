"""Calendar repository (SQL only)."""

import uuid
from datetime import datetime
from typing import Any, List, Optional

import aiosqlite

from opti.core.errors import DatabaseError, NotFoundError
from opti.domains.calendar.models import CalendarSlot


def _to_db_sync_direction(value: Optional[str]) -> Optional[str]:
    """Map domain sync_direction values to DB-allowed values."""
    if value == "from_external":
        return "readonly"
    if value == "to_external":
        return "writeonly"
    return value


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO string."""
    return dt.isoformat() if dt else None


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    """Convert ISO string to datetime."""
    return datetime.fromisoformat(value) if value else None


class CalendarRepository:
    """Repository for calendar slot data operations."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    def _row_to_slot(self, row: Any) -> CalendarSlot:
        """Helper to convert database row to CalendarSlot model."""
        # Map DB sync_direction back to domain values
        db_sync_direction = (
            row["sync_direction"]
            if "sync_direction" in row.keys()
            else "bidirectional"
        )
        domain_sync_direction = db_sync_direction
        if db_sync_direction == "readonly":
            domain_sync_direction = "from_external"
        elif db_sync_direction == "writeonly":
            domain_sync_direction = "to_external"

        return CalendarSlot(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            start_time=_from_iso(row["start_time"]),
            end_time=_from_iso(row["end_time"]),
            location=row["location"],
            all_day=bool(row["all_day"]),
            created_at=_from_iso(row["created_at"]),
            updated_at=_from_iso(row["updated_at"]),
            external_id=row["external_id"] if "external_id" in row.keys() else None,
            sync_status=row["sync_status"] if "sync_status" in row.keys() else "not_synced",
            last_sync_at=(
                _from_iso(row["last_sync_at"])
                if "last_sync_at" in row.keys() and row["last_sync_at"]
                else None
            ),
            sync_error=row["sync_error"] if "sync_error" in row.keys() else None,
            sync_direction=domain_sync_direction,
        )

    async def list_slots(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[CalendarSlot]:
        """Get list of calendar slots with optional date filtering using overlap semantics."""
        try:
            query = """
                SELECT id, title, description, start_time, end_time, location,
                       all_day, created_at, updated_at, external_id, sync_status,
                       last_sync_at, sync_error, sync_direction
                FROM calendar_slots
            """
            params = []

            # Use overlap semantics: event overlaps with [start_date, end_date) if:
            # event.end_time > start_date AND event.start_time < end_date
            if start_date and end_date:
                query += " WHERE end_time > ? AND start_time < ?"
                params.extend([_to_iso(start_date), _to_iso(end_date)])
            elif start_date:
                query += " WHERE end_time > ?"
                params.append(_to_iso(start_date))
            elif end_date:
                query += " WHERE start_time < ?"
                params.append(_to_iso(end_date))

            query += " ORDER BY start_time ASC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor = await self.connection.execute(query, params)
            rows = await cursor.fetchall()

            return [self._row_to_slot(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"Failed to list calendar slots: {e}")

    async def count_slots(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> int:
        """Count calendar slots with optional date filtering using overlap semantics."""
        try:
            query = "SELECT COUNT(*) FROM calendar_slots"
            params = []

            # Use overlap semantics: event overlaps with [start_date, end_date) if:
            # event.end_time > start_date AND event.start_time < end_date
            if start_date and end_date:
                query += " WHERE end_time > ? AND start_time < ?"
                params.extend([_to_iso(start_date), _to_iso(end_date)])
            elif start_date:
                query += " WHERE end_time > ?"
                params.append(_to_iso(start_date))
            elif end_date:
                query += " WHERE start_time < ?"
                params.append(_to_iso(end_date))

            cursor = await self.connection.execute(query, params)
            result = await cursor.fetchone()
            return result[0]
        except Exception as e:
            raise DatabaseError(f"Failed to count calendar slots: {e}")

    async def get_slot_by_id(self, slot_id: str) -> CalendarSlot:
        """Get calendar slot by ID."""
        try:
            query = """
                SELECT id, title, description, start_time, end_time, location,
                       all_day, created_at, updated_at, external_id, sync_status,
                       last_sync_at, sync_error, sync_direction
                FROM calendar_slots
                WHERE id = ?
            """
            cursor = await self.connection.execute(query, (slot_id,))
            row = await cursor.fetchone()

            if not row:
                raise NotFoundError("Calendar slot not found", {"slot_id": slot_id})

            return self._row_to_slot(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to get calendar slot: {e}", {"slot_id": slot_id})

    async def create_slot(
        self,
        title: str,
        start_time: datetime,
        end_time: datetime,
        description: Optional[str] = None,
        location: Optional[str] = None,
        all_day: bool = False,
        *,
        commit: bool = True,
    ) -> CalendarSlot:
        """Create a new calendar slot."""
        try:
            slot_id = str(uuid.uuid4())
            now = _to_iso(datetime.now())

            query = """
                INSERT INTO calendar_slots (
                    id, title, description, start_time, end_time, location, all_day,
                    created_at, updated_at, external_id, sync_status, last_sync_at,
                    sync_error, sync_direction
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING id, title, description, start_time, end_time, location, all_day,
                          created_at, updated_at, external_id, sync_status, last_sync_at,
                          sync_error, sync_direction
            """
            params = [
                slot_id,
                title,
                description,
                _to_iso(start_time),
                _to_iso(end_time),
                location,
                1 if all_day else 0,
                now,
                now,
                None,
                'not_synced',
                None,
                None,
                _to_db_sync_direction('to_external')
            ]

            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            if commit:
                await self.connection.commit()

            return self._row_to_slot(row)
        except Exception as e:
            raise DatabaseError(f"Failed to create calendar slot: {e}")

    async def update_slot(self, slot_id: str, **kwargs) -> CalendarSlot:
        """Update calendar slot fields."""
        try:
            updates = []
            params = []

            for field, value in kwargs.items():
                if value is not None:
                    if field in ["start_time", "end_time"] and isinstance(value, datetime):
                        updates.append(f"{field} = ?")
                        params.append(_to_iso(value))
                    elif field == "all_day":
                        updates.append(f"{field} = ?")
                        params.append(1 if value else 0)
                    elif field == "sync_direction":
                        updates.append(f"{field} = ?")
                        params.append(_to_db_sync_direction(value))
                    else:
                        updates.append(f"{field} = ?")
                        params.append(value)

            if not updates:
                return await self.get_slot_by_id(slot_id)

            updates.append("updated_at = ?")
            params.append(_to_iso(datetime.now()))
            params.append(slot_id)

            query = f"""
                UPDATE calendar_slots
                SET {', '.join(updates)}
                WHERE id = ?
                RETURNING id, title, description, start_time, end_time, location, all_day,
                          created_at, updated_at, external_id, sync_status, last_sync_at,
                          sync_error, sync_direction
            """

            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()

            if not row:
                raise NotFoundError("Calendar slot not found", {"slot_id": slot_id})

            return self._row_to_slot(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update calendar slot: {e}", {"slot_id": slot_id})

    async def delete_slot(self, slot_id: str) -> None:
        """Delete calendar slot by ID."""
        try:
            query = "DELETE FROM calendar_slots WHERE id = ?"
            cursor = await self.connection.execute(query, (slot_id,))
            await self.connection.commit()

            if cursor.rowcount == 0:
                raise NotFoundError("Calendar slot not found", {"slot_id": slot_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to delete calendar slot: {e}", {"slot_id": slot_id})

    async def get_slot_by_external_id(self, external_id: str) -> Optional[CalendarSlot]:
        """Get calendar slot by external ID."""
        try:
            query = """
                SELECT id, title, description, start_time, end_time, location,
                       all_day, created_at, updated_at, external_id, sync_status,
                       last_sync_at, sync_error, sync_direction
                FROM calendar_slots
                WHERE external_id = ?
            """
            cursor = await self.connection.execute(query, (external_id,))
            row = await cursor.fetchone()

            if not row:
                return None

            return self._row_to_slot(row)
        except Exception as e:
            raise DatabaseError(f"Failed to get calendar slot by external ID: {e}")

    async def update_sync_status(
        self,
        slot_id: str,
        sync_status: str,
        sync_error: Optional[str] = None,
        last_sync_at: Optional[datetime] = None,
    ) -> CalendarSlot:
        """Update sync status for a calendar slot."""
        try:
            updates = {
                "sync_status": sync_status,
                "sync_error": sync_error,
            }
            if last_sync_at:
                updates["last_sync_at"] = _to_iso(last_sync_at)

            return await self.update_slot(slot_id, **updates)
        except Exception as e:
            raise DatabaseError(f"Failed to update sync status: {e}")
    async def clear_projection_state(self, slot_id: str) -> CalendarSlot:
        """Clear disposable Apple projection linkage for an Opti-owned slot."""
        try:
            query = """
                UPDATE calendar_slots
                SET external_id = NULL,
                    sync_status = 'not_synced',
                    last_sync_at = NULL,
                    sync_error = NULL,
                    sync_direction = ?,
                    updated_at = ?
                WHERE id = ?
                RETURNING id, title, description, start_time, end_time, location, all_day,
                          created_at, updated_at, external_id, sync_status, last_sync_at,
                          sync_error, sync_direction
            """
            cursor = await self.connection.execute(
                query,
                (_to_db_sync_direction('to_external'), _to_iso(datetime.now()), slot_id),
            )
            row = await cursor.fetchone()
            await self.connection.commit()

            if not row:
                raise NotFoundError("Calendar slot not found", {"slot_id": slot_id})

            return self._row_to_slot(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to clear projection state: {e}", {"slot_id": slot_id})
