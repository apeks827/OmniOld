"""Notification domain models."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class NotificationStatus(str, Enum):
    """Notification delivery status."""
    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"


class NotificationType(str, Enum):
    """Notification type taxonomy."""
    MORNING_BRIEF = "morning_brief"
    EVENING_REVIEW = "evening_review"
    MIDDAY_REPLAN = "midday_replan"


@dataclass
class Notification:
    """Notification domain model."""
    
    id: str
    type: NotificationType
    recipient: str
    channel: str
    payload_json: str
    status: NotificationStatus
    orchestration_run_id: Optional[str]
    created_at: datetime
    delivered_at: Optional[datetime] = None
    error_message: Optional[str] = None
