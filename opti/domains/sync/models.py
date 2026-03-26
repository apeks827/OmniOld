"""iOS sync domain models."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class SyncStatus(str, Enum):
    """Sync status for entities."""
    NOT_SYNCED = "not_synced"
    PENDING = "pending"
    SYNCED = "synced"
    FAILED = "failed"


class SyncDirection(str, Enum):
    """Sync direction for entities."""
    BIDIRECTIONAL = "bidirectional"
    READONLY = "readonly"
    WRITEONLY = "writeonly"
    FROM_EXTERNAL = "from_external"
    TO_EXTERNAL = "to_external"


class ServiceType(str, Enum):
    """Apple service types."""
    APPLE_CALENDAR = "apple_calendar"
    APPLE_REMINDERS = "apple_reminders"


class SyncType(str, Enum):
    """Sync trigger type."""
    SCHEDULED = "scheduled"
    MANUAL = "manual"


class SyncHistoryStatus(str, Enum):
    """Sync history status."""
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class SyncConfig:
    """Sync configuration for a service."""
    id: str
    service_type: ServiceType
    config_data: str  # JSON with encrypted credentials
    enabled: bool
    last_sync_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


@dataclass
class SyncHistory:
    """Sync execution history record."""
    id: str
    service_type: ServiceType
    sync_type: SyncType
    started_at: datetime
    completed_at: Optional[datetime]
    duration_seconds: Optional[int]
    status: SyncHistoryStatus
    result_data: Optional[str]  # JSON
    details_data: Optional[str]  # JSON
    error_code: Optional[str]
    error_message: Optional[str]
    correlation_id: Optional[str]
    created_at: datetime


@dataclass
class SyncResult:
    """Result of a sync operation."""
    events_fetched: int = 0
    events_imported: int = 0
    events_pushed: int = 0
    events_updated: int = 0
    events_skipped: int = 0
    reminders_fetched: int = 0
    reminders_imported: int = 0
    reminders_skipped: int = 0
    errors: list = None

    def __post_init__(self):
        if self.errors is None:
            self.errors = []
