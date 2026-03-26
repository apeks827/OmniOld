"""Notification service (business logic)."""

import json
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from opti.core.config import get_settings
from opti.domains.notifications.models import Notification, NotificationStatus, NotificationType
from opti.domains.notifications.repository import NotificationRepository
from opti.domains.settings.repository import SettingsRepository

logger = logging.getLogger(__name__)


class NotificationService:
    """Service for notification business logic."""

    def __init__(
        self,
        notification_repo: NotificationRepository,
        settings_repo: SettingsRepository
    ) -> None:
        self.notification_repo = notification_repo
        self.settings_repo = settings_repo
        self._settings = get_settings()

    async def create_notification(
        self,
        notification_type: NotificationType,
        recipient: str,
        channel: str,
        payload: Dict[str, Any],
        orchestration_run_id: Optional[str] = None
    ) -> Notification:
        """Create a new notification record."""
        notification = Notification(
            id=f"notif_{uuid.uuid4().hex[:12]}",
            type=notification_type,
            recipient=recipient,
            channel=channel,
            payload_json=json.dumps(payload),
            status=NotificationStatus.PENDING,
            orchestration_run_id=orchestration_run_id,
            created_at=datetime.now(),
        )

        return await self.notification_repo.create_notification(notification)

    async def mark_delivered(
        self,
        notification_id: str,
        delivered_at: Optional[datetime] = None
    ) -> None:
        """Mark notification as delivered."""
        if delivered_at is None:
            delivered_at = datetime.now()

        await self.notification_repo.update_notification_status(
            notification_id=notification_id,
            status=NotificationStatus.DELIVERED,
            delivered_at=delivered_at,
            error_message=None
        )

    async def mark_failed(
        self,
        notification_id: str,
        error_message: str
    ) -> None:
        """Mark notification as failed with error message."""
        await self.notification_repo.update_notification_status(
            notification_id=notification_id,
            status=NotificationStatus.FAILED,
            delivered_at=None,
            error_message=error_message
        )

    async def get_notification(self, notification_id: str) -> Optional[Notification]:
        """Get notification by ID."""
        return await self.notification_repo.get_notification_by_id(notification_id)

    async def list_notifications(
        self,
        recipient: Optional[str] = None,
        status: Optional[NotificationStatus] = None,
        limit: int = 20
    ) -> List[Notification]:
        """List notifications with optional filters."""
        return await self.notification_repo.list_notifications(
            recipient=recipient,
            status=status,
            limit=limit
        )

    async def are_notifications_enabled(self) -> bool:
        """Check if notifications are enabled in settings."""
        try:
            setting = await self.settings_repo.get_setting("notifications_enabled")
            return setting.value.lower() == "true"
        except Exception as e:
            logger.warning(f"Failed to check notifications_enabled setting: {e}")
            return True  # Default to enabled if setting not found

    async def get_delivery_target(self) -> tuple[str, str]:
        """
        Resolve delivery channel and recipient.

        Priority:
        1. DB settings, if present
        2. Environment/app config defaults
        """
        channel = self._settings.notification_channel
        recipient = self._settings.notification_recipient

        try:
            channel_setting = await self.settings_repo.get_setting("notification_channel")
            if channel_setting.value.strip():
                channel = channel_setting.value.strip()
        except Exception:
            pass

        try:
            recipient_setting = await self.settings_repo.get_setting("notification_recipient")
            if recipient_setting.value.strip():
                recipient = recipient_setting.value.strip()
        except Exception:
            pass

        return channel, recipient
