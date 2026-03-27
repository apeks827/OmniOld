"""Calendar service (business rules only)."""

from datetime import datetime
from typing import Optional, List

from opti.domains.calendar.models import CalendarSlot
from opti.domains.calendar.repository import CalendarRepository
from opti.core.errors import NotFoundError, ValidationError, ConflictError


class CalendarService:
    """Service for calendar business logic."""

    def __init__(self, repository: CalendarRepository) -> None:
        self.repository = repository

    def _validate_time_range(self, start_time: datetime, end_time: datetime) -> None:
        """Ensure start_time is before end_time."""
        if start_time >= end_time:
            raise ValidationError("Start time must be before end time")

    async def get_slots(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> tuple[List[CalendarSlot], int]:
        """Get calendar slots and total count."""
        if start_date and end_date:
            self._validate_time_range(start_date, end_date)
            
        slots = await self.repository.list_slots(start_date, end_date, limit, offset)
        total = await self.repository.count_slots(start_date, end_date)
        
        return slots, total

    async def get_slot(self, slot_id: str) -> CalendarSlot:
        """Get calendar slot by ID."""
        return await self.repository.get_slot_by_id(slot_id)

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
        self._validate_time_range(start_time, end_time)
        
        return await self.repository.create_slot(
            title=title.strip(),
            start_time=start_time,
            end_time=end_time,
            description=description.strip() if description else None,
            location=location.strip() if location else None,
            all_day=all_day,
            commit=commit,
        )

    async def update_slot(
        self,
        slot_id: str,
        title: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        description: Optional[str] = None,
        location: Optional[str] = None,
        all_day: Optional[bool] = None
    ) -> CalendarSlot:
        """Update an existing calendar slot."""
        # Ensure slot exists and get current times for validation
        slot = await self.repository.get_slot_by_id(slot_id)

        if slot.is_imported_from_apple:
            raise ConflictError(
                "Imported Apple Calendar slots are read-only",
                {"slot_id": slot_id, "sync_direction": slot.sync_direction}
            )
        
        new_start = start_time if start_time is not None else slot.start_time
        new_end = end_time if end_time is not None else slot.end_time
        
        # Validate new time range if either changed
        if start_time is not None or end_time is not None:
            self._validate_time_range(new_start, new_end)
        
        updates = {}
        if title is not None:
            updates["title"] = title.strip()
            
        if description is not None:
            updates["description"] = description.strip() if description else None
            
        if location is not None:
            updates["location"] = location.strip() if location else None
            
        if start_time is not None:
            updates["start_time"] = start_time
            
        if end_time is not None:
            updates["end_time"] = end_time
            
        if all_day is not None:
            updates["all_day"] = all_day

        if not updates:
            return slot

        # Local edits to Opti-owned Apple-backed slots should be exported on next sync.
        if slot.external_id and not slot.is_imported_from_apple:
            updates["sync_status"] = "pending"
            updates["sync_error"] = None
            updates["last_sync_at"] = None
            if "sync_direction" not in updates:
                updates["sync_direction"] = slot.sync_direction or "bidirectional"
            
        return await self.repository.update_slot(slot_id, **updates)

    async def delete_slot(self, slot_id: str) -> None:
        """Delete calendar slot by ID."""
        slot = await self.repository.get_slot_by_id(slot_id)
        
        if slot.is_imported_from_apple:
            raise ConflictError(
                "Imported Apple Calendar slots are read-only and cannot be deleted",
                {"slot_id": slot_id, "sync_direction": slot.sync_direction}
            )
        
        await self.repository.delete_slot(slot_id)