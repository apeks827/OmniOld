"""Calendar sync API endpoints."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from opti.api.deps import get_db_connection
from opti.domains.sync.service import SyncService
from opti.domains.sync.repository import SyncRepository
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.inbox.repository import InboxRepository
from opti.domains.calendar.service import CalendarService

router = APIRouter(prefix="/calendar", tags=["calendar-sync"])


# Request/Response models
class RetrySyncRequest(BaseModel):
    pass  # Currently empty, but allows for future expansion


async def get_sync_service(conn = Depends(get_db_connection)) -> SyncService:
    """Dependency to get sync service."""
    sync_repo = SyncRepository(conn)
    calendar_repo = CalendarRepository(conn)
    inbox_repo = InboxRepository(conn)
    return SyncService(sync_repo, calendar_repo, inbox_repo)


async def get_calendar_service(conn = Depends(get_db_connection)) -> CalendarService:
    """Dependency to get calendar service."""
    calendar_repo = CalendarRepository(conn)
    return CalendarService(calendar_repo)


@router.get("/slots/{slot_id}/sync", status_code=status.HTTP_200_OK)
async def get_slot_sync_status(
    slot_id: str,
    calendar_service: CalendarService = Depends(get_calendar_service),
):
    """Get sync status for a specific calendar slot."""
    slot = await calendar_service.get_slot(slot_id)
    
    return {
        "slot_id": slot.id,
        "external_id": slot.external_id,
        "sync_status": slot.sync_status,
        "sync_direction": slot.sync_direction,
        "last_sync_at": slot.last_sync_at.isoformat() if slot.last_sync_at else None,
        "sync_error": slot.sync_error,
        "sync_context": {
            "source": "apple_calendar_projection" if slot.sync_direction != "from_external" else "apple_calendar",
            "direction": slot.sync_direction,
            "projected_at": slot.last_sync_at.isoformat() if slot.last_sync_at else None,
            "last_updated_at": slot.updated_at.isoformat(),
        } if slot.external_id else None,
    }


@router.post("/slots/{slot_id}/sync/retry", status_code=status.HTTP_200_OK)
async def retry_slot_sync(
    slot_id: str,
    payload: RetrySyncRequest,
    sync_service: SyncService = Depends(get_sync_service),
    calendar_service: CalendarService = Depends(get_calendar_service),
):
    """Retry sync for a failed calendar slot."""
    # Update the sync status to pending to retry
    calendar_repo = calendar_service.repository
    await calendar_repo.update_sync_status(
        slot_id=slot_id,
        sync_status="pending",
        sync_error=None,
    )
    
    return {
        "success": True,
        "message": "Sync retry initiated for slot",
        "sync_status": "pending",
    }
