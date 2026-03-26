"""Error events domain."""

from opti.domains.error_events.models import (
    ErrorEvent,
    ErrorLevel,
    ErrorSource,
    ErrorEventQuery,
    ErrorEventStats,
)
from opti.domains.error_events.repository import ErrorEventRepository
from opti.domains.error_events.service import ErrorEventService
from opti.domains.error_events.schemas import (
    FrontendErrorReport,
    ErrorEventResponse,
    ErrorEventListResponse,
    ErrorStatsResponse,
    BulkFrontendErrorReport,
)

__all__ = [
    "ErrorEvent",
    "ErrorLevel",
    "ErrorSource",
    "ErrorEventQuery",
    "ErrorEventStats",
    "ErrorEventRepository",
    "ErrorEventService",
    "FrontendErrorReport",
    "ErrorEventResponse",
    "ErrorEventListResponse",
    "ErrorStatsResponse",
    "BulkFrontendErrorReport",
]
