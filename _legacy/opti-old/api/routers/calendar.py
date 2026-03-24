"""Calendar API router."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException

from opti.api.deps import get_db
from opti.api.schemas.calendar import (
    CalendarSlotCreateRequest,
    CalendarSlotUpdateRequest,
    CalendarSlotResponse,
    CalendarSlotFilter,
    CalendarSlotListResponse,
)
from opti.db.connection import Database
from opti.domain.calendar import CalendarSlotService
from opti.domain.calendar.models import CalendarSlotCreate, CalendarSlotUpdate
from opti.shared.errors import ConflictError, NotFoundError, ValidationError

router = APIRouter(prefix="/api/v1/calendar", tags=["calendar"])


@router.post("/slots", response_model=CalendarSlotResponse)
async def create_calendar_slot(
    request: CalendarSlotCreateRequest,
    db: Database = Depends(get_db),
) -> CalendarSlotResponse:
    """Create a new calendar slot."""
    try:
        service = CalendarSlotService(db)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth

        # Convert API schema to domain model
        slot_data = CalendarSlotCreate(**request.model_dump())
        slot = await service.create_slot(user_id, slot_data)
        return CalendarSlotResponse.model_validate(slot)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/slots", response_model=CalendarSlotListResponse)
async def list_calendar_slots(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    slot_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Database = Depends(get_db),
) -> CalendarSlotListResponse:
    """List calendar slots for the authenticated user."""
    try:
        from datetime import datetime

        service = CalendarSlotService(db)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth

        # Parse datetime strings if provided
        start_dt = datetime.fromisoformat(start_date) if start_date else None
        end_dt = datetime.fromisoformat(end_date) if end_date else None

        slots = await service.list_slots(
            user_id=user_id,
            start_date=start_dt,
            end_date=end_dt,
            slot_type=slot_type,
            status=status,
            limit=limit,
            offset=offset,
        )

        return CalendarSlotListResponse(
            slots=[CalendarSlotResponse.model_validate(slot) for slot in slots],
            total=len(slots),
            limit=limit,
            offset=offset,
        )
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/slots/{slot_id}", response_model=CalendarSlotResponse)
async def get_calendar_slot(
    slot_id: str,
    db: Database = Depends(get_db),
) -> CalendarSlotResponse:
    """Get a calendar slot by ID."""
    try:
        service = CalendarSlotService(db)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth

        slot = await service.get_slot(slot_id, user_id)
        return CalendarSlotResponse.model_validate(slot)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/slots/{slot_id}", response_model=CalendarSlotResponse)
async def update_calendar_slot(
    slot_id: str,
    request: CalendarSlotUpdateRequest,
    db: Database = Depends(get_db),
) -> CalendarSlotResponse:
    """Update a calendar slot."""
    try:
        service = CalendarSlotService(db)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth

        # Convert API schema to domain model
        updates = CalendarSlotUpdate(**request.model_dump(exclude_unset=True))
        slot = await service.update_slot(slot_id, user_id, updates)
        return CalendarSlotResponse.model_validate(slot)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/slots/{slot_id}")
async def delete_calendar_slot(
    slot_id: str,
    db: Database = Depends(get_db),
) -> dict:
    """Delete a calendar slot."""
    try:
        service = CalendarSlotService(db)
        user_id = "placeholder_user_id"  # In a real app, this would come from auth

        await service.delete_slot(slot_id, user_id)
        return {"message": "Calendar slot deleted successfully"}
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))