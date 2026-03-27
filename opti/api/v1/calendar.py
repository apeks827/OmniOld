"""Calendar API router (HTTP only)."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status

from opti.api.deps import get_calendar_service
from opti.domains.calendar.models import CalendarSlot
from opti.domains.calendar.schemas import (
    CalendarSlotCreate,
    CalendarSlotListResponse,
    CalendarSlotResponse,
    CalendarSlotUpdate,
)
from opti.domains.calendar.service import CalendarService

router = APIRouter(prefix="/calendar", tags=["calendar"])


def _to_slot_response(slot: CalendarSlot) -> CalendarSlotResponse:
    """Convert domain model to API response with source semantics."""
    source = "apple" if slot.is_imported_from_apple else "opti"
    read_only = slot.is_imported_from_apple

    return CalendarSlotResponse(
        id=slot.id,
        title=slot.title,
        description=slot.description,
        start_time=slot.start_time,
        end_time=slot.end_time,
        location=slot.location,
        all_day=slot.all_day,
        created_at=slot.created_at,
        updated_at=slot.updated_at,
        source=source,
        read_only=read_only,
        sync_status=slot.sync_status,
        sync_error=slot.sync_error,
    )


@router.get(
    "/slots",
    response_model=CalendarSlotListResponse,
    summary="List calendar slots",
    description="Retrieve a paginated list of calendar slots with optional date filtering.",
    responses={
        200: {"description": "Successful slot list response"},
        422: {"description": "Invalid query parameters"}
    }
)
async def list_slots(
    start_date: Optional[str] = Query(
        None,
        description="Filter slots starting from this date/time (ISO 8601 format)",
        examples=["2024-12-31T00:00:00", "2025-01-01T00:00:00"]
    ),
    end_date: Optional[str] = Query(
        None,
        description="Filter slots ending before this date/time (ISO 8601 format)",
        examples=["2024-12-31T23:59:59", "2025-01-01T23:59:59"]
    ),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    service: CalendarService = Depends(get_calendar_service),
) -> CalendarSlotListResponse:
    """Get paginated list of calendar slots."""
    start_dt = datetime.fromisoformat(start_date) if start_date else None
    end_dt = datetime.fromisoformat(end_date) if end_date else None

    slots, total = await service.get_slots(
        start_date=start_dt,
        end_date=end_dt,
        limit=limit,
        offset=offset
    )
    return CalendarSlotListResponse(
        slots=[_to_slot_response(slot) for slot in slots],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/slots",
    response_model=CalendarSlotResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create calendar slot",
    description="Create a new calendar slot with the provided details.",
    responses={
        201: {"description": "Slot created successfully"},
        422: {"description": "Invalid slot data"}
    }
)
async def create_slot(
    payload: CalendarSlotCreate,
    service: CalendarService = Depends(get_calendar_service),
) -> CalendarSlotResponse:
    """Create a new calendar slot."""
    slot = await service.create_slot(
        title=payload.title,
        start_time=payload.start_time,
        end_time=payload.end_time,
        description=payload.description,
        location=payload.location,
        all_day=payload.all_day,
    )
    return _to_slot_response(slot)


@router.get(
    "/slots/{slot_id}",
    response_model=CalendarSlotResponse,
    summary="Get calendar slot",
    description="Retrieve a specific calendar slot by ID.",
    responses={
        200: {"description": "Slot found"},
        404: {"description": "Slot not found"}
    }
)
async def get_slot(
    slot_id: str,
    service: CalendarService = Depends(get_calendar_service),
) -> CalendarSlotResponse:
    """Get calendar slot by ID."""
    slot = await service.get_slot(slot_id)
    return _to_slot_response(slot)


@router.patch(
    "/slots/{slot_id}",
    response_model=CalendarSlotResponse,
    summary="Update calendar slot",
    description="Update specific fields of a calendar slot.",
    responses={
        200: {"description": "Slot updated successfully"},
        404: {"description": "Slot not found"},
        422: {"description": "Invalid update data"}
    }
)
async def update_slot(
    slot_id: str,
    payload: CalendarSlotUpdate,
    service: CalendarService = Depends(get_calendar_service),
) -> CalendarSlotResponse:
    """Update calendar slot fields."""
    slot = await service.update_slot(
        slot_id=slot_id,
        title=payload.title,
        start_time=payload.start_time,
        end_time=payload.end_time,
        description=payload.description,
        location=payload.location,
        all_day=payload.all_day,
    )
    return _to_slot_response(slot)


@router.delete(
    "/slots/{slot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete calendar slot",
    description="Permanently delete a calendar slot by ID.",
    responses={
        204: {"description": "Slot deleted successfully"},
        404: {"description": "Slot not found"}
    }
)
async def delete_slot(
    slot_id: str,
    service: CalendarService = Depends(get_calendar_service),
) -> Response:
    """Delete calendar slot by ID."""
    await service.delete_slot(slot_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
