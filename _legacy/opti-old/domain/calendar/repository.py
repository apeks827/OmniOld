"""Repository layer for calendar slot data access."""
import json
from datetime import datetime, timezone
from typing import List, Optional

from opti.db.connection import Database
from opti.domain.calendar.models import CalendarSlot, CalendarSlotCreate, CalendarSlotUpdate
from opti.shared.errors import RepositoryError


class CalendarSlotRepository:
    """Repository for calendar slot data operations."""

    def __init__(self, db: Database):
        self.db = db

    async def create(self, slot_data: CalendarSlotCreate, user_id: str) -> CalendarSlot:
        """Create a new calendar slot."""
        from uuid import uuid4

        slot = CalendarSlot(
            id=str(uuid4()),
            user_id=user_id,
            title=slot_data.title,
            description=slot_data.description,
            start_time=slot_data.start_time,
            end_time=slot_data.end_time,
            slot_type=slot_data.slot_type,
            priority=slot_data.priority,
            status=slot_data.status,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )

        async with self.db.transaction() as conn:
            await conn.execute(
                """
                INSERT INTO calendar_slots (
                    id, user_id, title, description, start_time, end_time, 
                    slot_type, priority, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    slot.id,
                    slot.user_id,
                    slot.title,
                    slot.description,
                    slot.start_time.isoformat(),
                    slot.end_time.isoformat(),
                    slot.slot_type,
                    slot.priority,
                    slot.status,
                    slot.created_at.isoformat(),
                    slot.updated_at.isoformat(),
                ),
            )

        return slot

    async def get_by_id(self, slot_id: str) -> Optional[CalendarSlot]:
        """Get a calendar slot by its ID."""
        async with self.db.get_connection() as conn:
            cursor = await conn.execute(
                """
                SELECT id, user_id, title, description, start_time, end_time,
                       slot_type, priority, status, created_at, updated_at
                FROM calendar_slots
                WHERE id = ?
                """,
                (slot_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return self._row_to_slot(row)

    async def get_by_user(
        self,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        slot_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[CalendarSlot]:
        """Get calendar slots for a user with optional filters."""
        query = """
            SELECT id, user_id, title, description, start_time, end_time,
                   slot_type, priority, status, created_at, updated_at
            FROM calendar_slots
            WHERE user_id = ?
        """
        params = [user_id]

        if start_date:
            query += " AND start_time >= ?"
            params.append(start_date.isoformat())

        if end_date:
            query += " AND end_time <= ?"
            params.append(end_date.isoformat())

        if slot_type:
            query += " AND slot_type = ?"
            params.append(slot_type)

        if status:
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY start_time ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        async with self.db.get_connection() as conn:
            cursor = await conn.execute(query, params)
            rows = await cursor.fetchall()

            return [self._row_to_slot(row) for row in rows]

    async def get_by_time_range(
        self, user_id: str, start_time: datetime, end_time: datetime
    ) -> List[CalendarSlot]:
        """Get calendar slots that overlap with a given time range."""
        async with self.db.get_connection() as conn:
            cursor = await conn.execute(
                """
                SELECT id, user_id, title, description, start_time, end_time,
                       slot_type, priority, status, created_at, updated_at
                FROM calendar_slots
                WHERE user_id = ?
                  AND start_time < ? 
                  AND end_time > ?
                ORDER BY start_time ASC
                """,
                (user_id, end_time.isoformat(), start_time.isoformat()),
            )
            rows = await cursor.fetchall()

            return [self._row_to_slot(row) for row in rows]

    async def get_conflicts(
        self,
        user_id: str,
        start_time: datetime,
        end_time: datetime,
        exclude_slot_id: Optional[str] = None,
    ) -> List[CalendarSlot]:
        """Find calendar slots that conflict with the given time range."""
        query = """
            SELECT id, user_id, title, description, start_time, end_time,
                   slot_type, priority, status, created_at, updated_at
            FROM calendar_slots
            WHERE user_id = ?
              AND start_time < ?
              AND end_time > ?
        """
        params = [user_id, end_time.isoformat(), start_time.isoformat()]

        if exclude_slot_id:
            query += " AND id != ?"
            params.append(exclude_slot_id)

        async with self.db.get_connection() as conn:
            cursor = await conn.execute(query, params)
            rows = await cursor.fetchall()

            return [self._row_to_slot(row) for row in rows]

    async def update(self, slot_id: str, updates: CalendarSlotUpdate) -> Optional[CalendarSlot]:
        """Update a calendar slot."""
        # Get existing slot first
        existing_slot = await self.get_by_id(slot_id)
        if not existing_slot:
            return None

        # Prepare update data
        update_data = updates.model_dump(exclude_unset=True)
        if not update_data:
            return existing_slot

        # Add updated_at timestamp
        update_data["updated_at"] = datetime.now(timezone.utc)

        # Handle special fields
        set_clauses = []
        values = []

        for field, value in update_data.items():
            if field in ["start_time", "end_time", "created_at", "updated_at"] and value is not None:
                set_clauses.append(f"{field} = ?")
                values.append(value.isoformat())
            elif field not in ["start_time", "end_time", "created_at", "updated_at"]:
                set_clauses.append(f"{field} = ?")
                values.append(value)

        if not set_clauses:
            return existing_slot

        values.append(slot_id)

        async with self.db.transaction() as conn:
            await conn.execute(
                f"""
                UPDATE calendar_slots
                SET {", ".join(set_clauses)}
                WHERE id = ?
                """,
                values,
            )

        return await self.get_by_id(slot_id)

    async def delete(self, slot_id: str) -> bool:
        """Delete a calendar slot."""
        async with self.db.transaction() as conn:
            cursor = await conn.execute(
                "DELETE FROM calendar_slots WHERE id = ?", (slot_id,)
            )
            return cursor.rowcount > 0

    def _row_to_slot(self, row) -> CalendarSlot:
        """Convert a database row to a CalendarSlot model."""
        (
            id,
            user_id,
            title,
            description,
            start_time_str,
            end_time_str,
            slot_type,
            priority,
            status,
            created_at_str,
            updated_at_str,
        ) = row

        return CalendarSlot(
            id=id,
            user_id=user_id,
            title=title,
            description=description,
            start_time=datetime.fromisoformat(start_time_str),
            end_time=datetime.fromisoformat(end_time_str),
            slot_type=slot_type,
            priority=priority,
            status=status,
            created_at=datetime.fromisoformat(created_at_str),
            updated_at=datetime.fromisoformat(updated_at_str),
        )