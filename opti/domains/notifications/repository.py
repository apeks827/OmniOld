"""Notification repository (SQL only)."""

from datetime import datetime
from typing import Any, List, Optional

import aiosqlite

from opti.core.errors import DatabaseError, NotFoundError
from opti.domains.notifications.models import (
    Notification,
    NotificationStatus,
    NotificationType,
)


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO string."""
    return dt.isoformat() if dt else None


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    """Convert ISO string to datetime."""
    return datetime.fromisoformat(value) if value else None


class NotificationRepository:
    """Repository for notification data operations."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    def _row_to_notification(self, row: Any) -> Notification:
        """Helper to convert database row to Notification model."""
        return Notification(
            id=row["id"],
            type=NotificationType(row["type"]),
            recipient=row["recipient"],
            channel=row["channel"],
            payload_json=row["payload_json"],
            status=NotificationStatus(row["status"]),
            orchestration_run_id=row["orchestration_run_id"],
            created_at=_from_iso(row["created_at"]) or datetime.now(),
            delivered_at=_from_iso(row["delivered_at"]),
            error_message=row["error_message"],
        )

    async def create_notification(
        self, notification: Notification, *, commit: bool = True
    ) -> Notification:
        """Create a new notification record."""
        try:
            query = """
                INSERT INTO notifications (
                    id, type, recipient, channel, payload_json, status,
                    orchestration_run_id, created_at, delivered_at, error_message
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = [
                notification.id,
                notification.type.value,
                notification.recipient,
                notification.channel,
                notification.payload_json,
                notification.status.value,
                notification.orchestration_run_id,
                _to_iso(notification.created_at),
                _to_iso(notification.delivered_at),
                notification.error_message,
            ]

            await self.connection.execute(query, params)
            if commit:
                await self.connection.commit()

            return notification
        except Exception as e:
            raise DatabaseError(f"Failed to create notification: {e}")

    async def update_notification_status(
        self,
        notification_id: str,
        status: NotificationStatus,
        delivered_at: Optional[datetime] = None,
        error_message: Optional[str] = None,
        *,
        commit: bool = True
    ) -> None:
        """Update notification delivery status atomically."""
        try:
            query = """
                UPDATE notifications
                SET status = ?, delivered_at = ?, error_message = ?
                WHERE id = ?
            """
            params = [
                status.value,
                _to_iso(delivered_at),
                error_message,
                notification_id,
            ]

            cursor = await self.connection.execute(query, params)
            if commit:
                await self.connection.commit()

            if cursor.rowcount == 0:
                raise NotFoundError("Notification not found", {"id": notification_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update notification status: {e}")

    async def get_notification_by_id(self, notification_id: str) -> Optional[Notification]:
        """Get notification by ID."""
        try:
            query = "SELECT * FROM notifications WHERE id = ?"
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, (notification_id,))
            row = await cursor.fetchone()

            if not row:
                return None

            return self._row_to_notification(row)
        except Exception as e:
            raise DatabaseError(f"Failed to get notification: {e}")

    async def list_notifications(
        self,
        recipient: Optional[str] = None,
        status: Optional[NotificationStatus] = None,
        limit: int = 20
    ) -> List[Notification]:
        """List notifications with optional filters."""
        try:
            query = "SELECT * FROM notifications WHERE 1=1"
            params: List[Any] = []

            if recipient:
                query += " AND recipient = ?"
                params.append(recipient)

            if status:
                query += " AND status = ?"
                params.append(status.value)

            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)

            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, params)
            rows = await cursor.fetchall()

            return [self._row_to_notification(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"Failed to list notifications: {e}")

    async def get_latest_notification_for_date(
        self,
        notification_type: NotificationType,
        target_date: str,
    ) -> Optional[Notification]:
        """Get the latest notification of a given type for a specific date."""
        try:
            query = """
                SELECT * FROM notifications
                WHERE type = ?
                AND date(created_at) = date(?)
                ORDER BY created_at DESC
                LIMIT 1
            """
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(
                query,
                (notification_type.value, target_date),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return self._row_to_notification(row)
        except Exception as e:
            raise DatabaseError(f"Failed to get latest notification for date: {e}")
