"""Notification domain schemas (Pydantic)."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from opti.domains.notifications.models import NotificationStatus, NotificationType


class NotificationResponse(BaseModel):
    """Schema for notification response."""
    
    id: str = Field(..., description="Notification ID")
    type: NotificationType = Field(..., description="Notification type")
    recipient: str = Field(..., description="Recipient identifier")
    channel: str = Field(..., description="Delivery channel")
    status: NotificationStatus = Field(..., description="Delivery status")
    orchestration_run_id: Optional[str] = Field(None, description="Linked orchestration run ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    delivered_at: Optional[datetime] = Field(None, description="Delivery timestamp")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class NotificationListResponse(BaseModel):
    """Schema for notification list response."""
    
    notifications: list[NotificationResponse] = Field(
        default_factory=list,
        description="List of notifications"
    )
    total: int = Field(..., description="Total count")
