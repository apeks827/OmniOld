"""Inbox sync API endpoints."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from opti.api.deps import get_db_connection
from opti.domains.sync.service import SyncService
from opti.domains.sync.repository import SyncRepository
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.inbox.repository import InboxRepository
from opti.domains.inbox.service import InboxService

router = APIRouter(prefix="/inbox", tags=["inbox-sync"])


# Request/Response models
class RetrySyncRequest(BaseModel):
    pass  # Currently empty, but allows for future expansion


async def get_sync_service(conn = Depends(get_db_connection)) -> SyncService:
    """Dependency to get sync service."""
    sync_repo = SyncRepository(conn)
    calendar_repo = CalendarRepository(conn)
    inbox_repo = InboxRepository(conn)
    return SyncService(sync_repo, calendar_repo, inbox_repo)


async def get_inbox_service(conn = Depends(get_db_connection)) -> InboxService:
    """Dependency to get inbox service."""
    inbox_repo = InboxRepository(conn)
    return InboxService(inbox_repo)


@router.get("/{item_id}/sync", status_code=status.HTTP_200_OK)
async def get_inbox_item_sync_status(
    item_id: str,
    inbox_service: InboxService = Depends(get_inbox_service),
):
    """Get sync status for a specific inbox item."""
    item = await inbox_service.get_item(item_id)
    
    return {
        "item_id": item.id,
        "external_id": item.external_id,
        "sync_status": item.sync_status,
        "sync_direction": item.sync_direction,
        "last_sync_at": item.last_sync_at.isoformat() if item.last_sync_at else None,
        "sync_error": item.sync_error,
        "sync_context": {
            "source": item.source,
            "imported_at": item.created_at.isoformat(),
            "external_id": item.external_id,
        } if item.external_id else None,
    }
