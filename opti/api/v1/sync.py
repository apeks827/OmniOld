"""iOS sync API router."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel

from opti.api.deps import get_db_connection
from opti.domains.sync.repository import SyncRepository
from opti.domains.sync.service import SyncService
from opti.domains.sync.models import ServiceType, SyncType
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.inbox.repository import InboxRepository

router = APIRouter(prefix="/sync/apple", tags=["sync"])


# Request/Response models
class ConfigureCalendarRequest(BaseModel):
    username: str
    password: str
    calendar_name: str = "Opti"
    sync_time_range_days: int = 90
    enabled: bool = True


class ConfigureRemindersRequest(BaseModel):
    username: str
    password: str
    reminders_list: str = "Inbox"
    enabled: bool = True


class TriggerSyncRequest(BaseModel):
    force: bool = False


class UpdateConfigRequest(BaseModel):
    service_type: str
    enabled: bool


async def get_sync_service(conn = Depends(get_db_connection)) -> SyncService:
    """Dependency to get sync service."""
    sync_repo = SyncRepository(conn)
    calendar_repo = CalendarRepository(conn)
    inbox_repo = InboxRepository(conn)
    return SyncService(sync_repo, calendar_repo, inbox_repo)


@router.post("/calendar/config", status_code=status.HTTP_200_OK)
async def configure_calendar_sync(
    payload: ConfigureCalendarRequest,
    service: SyncService = Depends(get_sync_service),
):
    """Configure Apple Calendar sync."""
    result = await service.configure_calendar_sync(
        username=payload.username,
        password=payload.password,
        calendar_name=payload.calendar_name,
        sync_time_range_days=payload.sync_time_range_days,
        enabled=payload.enabled,
    )
    return {
        "success": True,
        "message": "Apple Calendar sync configured successfully",
        "config": result,
    }


@router.post("/reminders/config", status_code=status.HTTP_200_OK)
async def configure_reminders_sync(
    payload: ConfigureRemindersRequest,
    service: SyncService = Depends(get_sync_service),
):
    """Configure Apple Reminders sync."""
    result = await service.configure_reminders_sync(
        username=payload.username,
        password=payload.password,
        reminders_list=payload.reminders_list,
        enabled=payload.enabled,
    )
    return {
        "success": True,
        "message": "Apple Reminders sync configured successfully",
        "config": result,
    }


@router.get("/config", status_code=status.HTTP_200_OK)
async def get_sync_config(
    service: SyncService = Depends(get_sync_service),
):
    """Get current sync configuration."""
    return await service.get_sync_config()


@router.patch("/config", status_code=status.HTTP_200_OK)
async def update_sync_config(
    payload: UpdateConfigRequest,
    service: SyncService = Depends(get_sync_service),
):
    """Update sync configuration enabled state."""
    service_type = ServiceType(payload.service_type)
    result = await service.update_sync_config(service_type=service_type, enabled=payload.enabled)
    return {
        "success": True,
        "message": "Sync configuration updated",
        "config": result,
    }


@router.delete("/config/{service_type}", status_code=status.HTTP_200_OK)
async def delete_sync_config(
    service_type: str,
    service: SyncService = Depends(get_sync_service),
):
    """Delete sync configuration."""
    service_type_enum = ServiceType(service_type)
    await service.delete_sync_config(service_type_enum)
    service_labels = {
        ServiceType.APPLE_CALENDAR: "Apple Calendar",
        ServiceType.APPLE_REMINDERS: "Apple Reminders",
    }
    return {
        "success": True,
        "message": f"{service_labels[service_type_enum]} sync configuration deleted",
    }


@router.post("/calendar/sync", status_code=status.HTTP_200_OK)
async def trigger_calendar_sync(
    payload: TriggerSyncRequest = TriggerSyncRequest(),
    service: SyncService = Depends(get_sync_service),
):
    """Manually trigger Apple Calendar sync."""
    result = await service.sync_calendar(sync_type=SyncType.MANUAL)
    return result


@router.post("/reminders/sync", status_code=status.HTTP_200_OK)
async def trigger_reminders_sync(
    payload: TriggerSyncRequest = TriggerSyncRequest(),
    service: SyncService = Depends(get_sync_service),
):
    """Manually trigger Apple Reminders sync."""
    result = await service.sync_reminders(sync_type=SyncType.MANUAL)
    return result


@router.get("/status", status_code=status.HTTP_200_OK)
async def get_sync_status(
    service: SyncService = Depends(get_sync_service),
):
    """Get current sync status for all services."""
    return await service.get_sync_status()


@router.get("/stats", status_code=status.HTTP_200_OK)
async def get_sync_stats(
    service: SyncService = Depends(get_sync_service),
):
    """Get aggregated sync statistics."""
    return await service.get_sync_stats()


@router.get("/history", status_code=status.HTTP_200_OK)
async def get_sync_history(
    service_type: Optional[str] = Query(None, description="Filter by service type"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    service: SyncService = Depends(get_sync_service),
):
    """Get sync history."""
    service_type_enum = ServiceType(service_type) if service_type else None
    return await service.get_sync_history(
        service_type=service_type_enum,
        limit=limit,
        offset=offset,
    )


@router.get("/history/{sync_id}", status_code=status.HTTP_200_OK)
async def get_sync_details(
    sync_id: str,
    service: SyncService = Depends(get_sync_service),
):
    """Get details of a specific sync operation."""
    sync_repo = service.sync_repo
    history = await sync_repo.get_history(sync_id)
    
    import json
    return {
        "sync_id": history.id,
        "service_type": history.service_type.value,
        "sync_type": history.sync_type.value,
        "started_at": history.started_at.isoformat(),
        "completed_at": history.completed_at.isoformat() if history.completed_at else None,
        "duration_seconds": history.duration_seconds,
        "status": history.status.value,
        "result": json.loads(history.result_data) if history.result_data else None,
        "details": json.loads(history.details_data) if history.details_data else None,
        "error_code": history.error_code,
        "error_message": history.error_message,
    }
