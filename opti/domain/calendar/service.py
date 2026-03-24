"""Service layer for calendar management."""
from datetime import datetime, timedelta
from typing import List, Optional

from opti.db.connection import Database
from opti.domain.calendar.models import (
    CalendarSlot,
    CalendarSlotCreate,
    CalendarSlotUpdate,
)
from opti.domain.calendar.repository import CalendarSlotRepository
from opti.shared.errors import ConflictError, NotFoundError, ValidationError


class CalendarSlotService:
    """Service for calendar slot business logic."""

    def __init__(self, repository: CalendarSlotRepository):
        self.repository = repository

    async def create_slot(self, user_id: str, slot_data: CalendarSlotCreate) -> CalendarSlot:
        """Create a new calendar slot."""
        self._validate_time_range(slot_data.start_time, slot_data.end_time)

        conflicts = await self.repository.get_conflicts(
            user_id=user_id,
            start_time=slot_data.start_time,
            end_time=slot_data.end_time,
        )
        if conflicts:
            raise ConflictError("Временной слот конфликтует с существующими событиями")

        return await self.repository.create(slot_data, user_id)

    async def get_slot(self, slot_id: str, user_id: str) -> CalendarSlot:
        """Get a calendar slot by ID."""
        slot = await self.repository.get_by_id(slot_id)
        if not slot:
            raise NotFoundError(f"Календарный слот не найден: {slot_id}")

        if slot.user_id != user_id:
            raise ValidationError("Календарный слот принадлежит другому пользователю")

        return slot

    async def list_slots(
        self,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        slot_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[CalendarSlot]:
        """List calendar slots for a user."""
        if limit > 1000:
            limit = 1000

        if start_date and end_date and end_date <= start_date:
            raise ValidationError("Конечная дата должна быть позже начальной")

        return await self.repository.get_by_user(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            slot_type=slot_type,
            status=status,
            limit=limit,
            offset=offset,
        )

    async def update_slot(
        self, slot_id: str, user_id: str, updates: CalendarSlotUpdate
    ) -> CalendarSlot:
        """Update a calendar slot."""
        existing = await self.get_slot(slot_id, user_id)

        new_start = updates.start_time if updates.start_time is not None else existing.start_time
        new_end = updates.end_time if updates.end_time is not None else existing.end_time
        self._validate_time_range(new_start, new_end)

        conflicts = await self.repository.get_conflicts(
            user_id=user_id,
            start_time=new_start,
            end_time=new_end,
            exclude_slot_id=slot_id,
        )
        if conflicts:
            raise ConflictError("Обновление создаёт конфликт с существующими событиями")

        updated = await self.repository.update(slot_id, updates)
        if not updated:
            raise NotFoundError(f"Календарный слот не найден: {slot_id}")

        return updated

    async def delete_slot(self, slot_id: str, user_id: str) -> None:
        """Delete a calendar slot."""
        await self.get_slot(slot_id, user_id)

        deleted = await self.repository.delete(slot_id)
        if not deleted:
            raise NotFoundError(f"Календарный слот не найден: {slot_id}")

    async def get_slots_by_time_range(
        self, user_id: str, start_time: datetime, end_time: datetime
    ) -> List[CalendarSlot]:
        """Get calendar slots within a specific time range."""
        self._validate_time_range(start_time, end_time)
        return await self.repository.get_by_time_range(user_id, start_time, end_time)

    async def create_recurring_slots(
        self,
        user_id: str,
        slot_data: CalendarSlotCreate,
        recurrence_pattern: str,
        count: int,
    ) -> List[CalendarSlot]:
        """Create recurring calendar slots."""
        if count < 1:
            raise ValidationError("Количество повторений должно быть не меньше 1")

        if recurrence_pattern not in {"daily", "weekly"}:
            raise ValidationError("Поддерживаются только daily и weekly повторения")

        delta = timedelta(days=1 if recurrence_pattern == "daily" else 7)
        created_slots: List[CalendarSlot] = []

        current_start = slot_data.start_time
        current_end = slot_data.end_time

        for _ in range(count):
            current_slot = CalendarSlotCreate(
                title=slot_data.title,
                description=slot_data.description,
                start_time=current_start,
                end_time=current_end,
                slot_type=slot_data.slot_type,
                priority=slot_data.priority,
                status=slot_data.status,
            )
            created_slots.append(await self.create_slot(user_id, current_slot))
            current_start += delta
            current_end += delta

        return created_slots

    @staticmethod
    def _validate_time_range(start_time: datetime, end_time: datetime) -> None:
        """Validate time range."""
        if end_time <= start_time:
            raise ValidationError("End time must be after start time")
