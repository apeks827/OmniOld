"""Calendar repository (SQL only)."""

from datetime import datetime
from typing import Optional, List, Any
import uuid

import aiosqlite

from opti.domains.calendar.models import CalendarSlot
from opti.core.errors import DatabaseError, NotFoundError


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
        return CalendarSlot(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            start_time=_from_iso(row["start_time"]),
            end_time=_from_iso(row["end_time"]),
            location=row["location"],
            all_day=bool(row["all_day"]),
            created_at=_from_iso(row["created_at"]),
            updated_at=_from_iso(row["updated_at"])
        )

    async def list_slots(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[CalendarSlot]:
        """Get list of calendar slots with optional date filtering."""
        try:
            query = """
                SELECT id, title, description, start_time, end_time, location, 
                       all_day, created_at, updated_at
                FROM calendar_slots
            """
            params = []
            
            if start_date and end_date:
                query += " WHERE start_time >= ? AND end_time <= ?"
                params.extend([_to_iso(start_date), _to_iso(end_date)])
            elif start_date:
                query += " WHERE start_time >= ?"
                params.append(_to_iso(start_date))
            elif end_date:
                query += " WHERE end_time <= ?"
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
        """Count calendar slots with optional date filtering."""
        try:
            query = "SELECT COUNT(*) FROM calendar_slots"
            params = []
            
            if start_date and end_date:
                query += " WHERE start_time >= ? AND end_time <= ?"
                params.extend([_to_iso(start_date), _to_iso(end_date)])
            elif start_date:
                query += " WHERE start_time >= ?"
                params.append(_to_iso(start_date))
            elif end_date:
                query += " WHERE end_time <= ?"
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
                       all_day, created_at, updated_at
                FROM calendar_slots
                WHERE id = ?
            """
            cursor = await self.connection.execute(query, (slot_id,))
            row = await cursor.fetchone()
            
            if not row:
                raise NotFoundError(f"Calendar slot not found", {"slot_id": slot_id})
            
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
                INSERT INTO calendar_slots (id, title, description, start_time, end_time, location, all_day, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING id, title, description, start_time, end_time, location, all_day, created_at, updated_at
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
                now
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
                RETURNING id, title, description, start_time, end_time, location, all_day, created_at, updated_at
            """
            
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            
            if not row:
                raise NotFoundError(f"Calendar slot not found", {"slot_id": slot_id})
            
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
                raise NotFoundError(f"Calendar slot not found", {"slot_id": slot_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to delete calendar slot: {e}", {"slot_id": slot_id})