"""Error events domain models."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, Any


class ErrorLevel(str, Enum):
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"
    WARNING = "WARNING"


class ErrorSource(str, Enum):
    BACKEND = "backend"
    FRONTEND = "frontend"
    ORCHESTRATION = "orchestration"


@dataclass
class ErrorEvent:
    """Error event domain model."""

    id: str
    timestamp: datetime
    level: ErrorLevel
    source: ErrorSource
    error_type: str
    message: str
    context: Optional[dict[str, Any]] = None
    stack_trace: Optional[str] = None
    correlation_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    created_at: Optional[datetime] = None


@dataclass
class ErrorEventQuery:
    """Query parameters for error event filtering."""

    level: Optional[ErrorLevel] = None
    source: Optional[ErrorSource] = None
    correlation_id: Optional[str] = None
    error_type: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    limit: int = 100
    offset: int = 0
    from_timestamp: Optional[datetime] = None
    to_timestamp: Optional[datetime] = None


@dataclass
class ErrorEventStats:
    """Aggregated error statistics."""

    total_count: int
    by_level: dict[str, int]
    by_source: dict[str, int]
    by_error_type: dict[str, int] = None
    recent_count: int = 0

    def __post_init__(self) -> None:
        if self.by_error_type is None:
            self.by_error_type = {}