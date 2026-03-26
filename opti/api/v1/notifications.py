"""Notification API router (optional for manual testing)."""

from typing import Optional
from fastapi import APIRouter, Depends, Query

from opti.api.deps import get_db_connection
from opti.domains.notifications.repository import NotificationRepository
from opti.domains.notifications.service import NotificationService
from opti.domains.notifications.schemas import NotificationResponse, NotificationListResponse
from opti.domains.notifications.models import NotificationStatus
from opti.domains.settings.repository import SettingsRepository

router = APIRouter(prefix="/notifications", tags=["notifications"])


def _to_notification_response(notification) -> NotificationResponse:
    """Convert Notification model to API response."""
    return NotificationResponse(
        id=notification.id,
        type=notification.type,
        recipient=notification.recipient,
        channel=notification.channel,
        status=notification.status,
        orchestration_run_id=notification.orchestration_run_id,
        created_at=notification.created_at,
        delivered_at=notification.delivered_at,
        error_message=notification.error_message,
    )


@router.get(
    "",
    response_model=NotificationListResponse,
    summary="List recent notifications",
    description="Retrieve recent notifications with optional filters.",
    responses={
        200: {"description": "Notification list"},
    }
)
async def list_notifications(
    recipient: Optional[str] = Query(None, description="Filter by recipient"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(default=20, ge=1, le=100, description="Page size limit"),
    connection = Depends(get_db_connection),
) -> NotificationListResponse:
    """List recent notifications."""
    notification_repo = NotificationRepository(connection)
    settings_repo = SettingsRepository(connection)
    service = NotificationService(notification_repo, settings_repo)
    
    status_filter = NotificationStatus(status) if status else None
    
    notifications = await service.list_notifications(
        recipient=recipient,
        status=status_filter,
        limit=limit
    )
    
    return NotificationListResponse(
        notifications=[_to_notification_response(n) for n in notifications],
        total=len(notifications)
    )


@router.get(
    "/{notification_id}",
    response_model=NotificationResponse,
    summary="Get notification detail",
    description="Retrieve detailed information about a specific notification.",
    responses={
        200: {"description": "Notification detail"},
        404: {"description": "Notification not found"}
    }
)
async def get_notification(
    notification_id: str,
    connection = Depends(get_db_connection),
) -> NotificationResponse:
    """Get notification by ID."""
    notification_repo = NotificationRepository(connection)
    settings_repo = SettingsRepository(connection)
    service = NotificationService(notification_repo, settings_repo)
    
    notification = await service.get_notification(notification_id)
    
    if not notification:
        from opti.core.errors import NotFoundError
        raise NotFoundError(f"Notification not found", {"id": notification_id})
    
    return _to_notification_response(notification)
