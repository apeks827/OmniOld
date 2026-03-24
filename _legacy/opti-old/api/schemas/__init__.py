"""API schemas."""
from opti.api.schemas.tasks import TaskCreateRequest, TaskUpdateRequest, TaskResponse
from opti.api.schemas.calendar import (
    CalendarSlotCreateRequest,
    CalendarSlotUpdateRequest,
    CalendarSlotResponse,
    CalendarSlotListResponse,
)

__all__ = [
    "TaskCreateRequest",
    "TaskUpdateRequest",
    "TaskResponse",
    "CalendarSlotCreateRequest",
    "CalendarSlotUpdateRequest",
    "CalendarSlotResponse",
    "CalendarSlotListResponse",
]
