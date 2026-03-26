"""Error events API router."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status, Request

from opti.api.deps import get_error_event_service
from opti.domains.error_events.models import ErrorLevel, ErrorSource, ErrorEventQuery
from opti.domains.error_events.schemas import (
    FrontendErrorReport,
    ErrorEventResponse,
    ErrorEventListResponse,
    ErrorStatsResponse,
    BulkFrontendErrorReport,
)
from opti.domains.error_events.service import ErrorEventService
from opti.core.logging import get_correlation_id

router = APIRouter(prefix="/errors", tags=["errors"])


def _to_error_event_response(event) -> ErrorEventResponse:
    """Convert ErrorEvent to ErrorEventResponse."""
    return ErrorEventResponse(
        id=event.id,
        timestamp=event.timestamp,
        level=event.level,
        source=event.source,
        error_type=event.error_type,
        message=event.message,
        context=event.context,
        stack_trace=event.stack_trace,
        correlation_id=event.correlation_id,
        user_id=event.user_id,
        session_id=event.session_id,
        created_at=event.created_at,
    )


@router.post(
    "/frontend",
    status_code=status.HTTP_201_CREATED,
    response_model=ErrorEventResponse,
    summary="Report frontend error",
    description="Capture a frontend error event for centralized error tracking.",
)
async def report_frontend_error(
    payload: FrontendErrorReport,
    request: Request,
    service: ErrorEventService = Depends(get_error_event_service),
) -> ErrorEventResponse:
    """Report a frontend error."""
    # Use correlation_id from payload or request context
    correlation_id = payload.correlation_id or getattr(request.state, "correlation_id", None) or get_correlation_id()
    
    event = await service.capture_frontend_error(
        error_type=payload.error_type,
        message=payload.message,
        context=payload.context,
        stack_trace=payload.stack_trace,
        correlation_id=correlation_id,
        user_id=payload.user_id,
        session_id=payload.session_id,
        level=payload.level,
        timestamp=payload.timestamp,
    )
    
    return _to_error_event_response(event)


@router.post(
    "/frontend/bulk",
    status_code=status.HTTP_201_CREATED,
    response_model=list[ErrorEventResponse],
    summary="Report multiple frontend errors",
    description="Batch report multiple frontend errors.",
)
async def report_frontend_errors_bulk(
    payload: BulkFrontendErrorReport,
    request: Request,
    service: ErrorEventService = Depends(get_error_event_service),
) -> list[ErrorEventResponse]:
    """Report multiple frontend errors."""
    events = []
    for error_report in payload.errors:
        correlation_id = error_report.correlation_id or getattr(request.state, "correlation_id", None) or get_correlation_id()
        
        event = await service.capture_frontend_error(
            error_type=error_report.error_type,
            message=error_report.message,
            context=error_report.context,
            stack_trace=error_report.stack_trace,
            correlation_id=correlation_id,
            user_id=error_report.user_id,
            session_id=error_report.session_id,
            level=error_report.level,
            timestamp=error_report.timestamp,
        )
        events.append(event)
    
    return [_to_error_event_response(event) for event in events]


@router.get(
    "",
    response_model=ErrorEventListResponse,
    summary="List error events",
    description="Retrieve error events with optional filtering.",
)
async def list_error_events(
    level: Optional[ErrorLevel] = Query(None, description="Filter by error level"),
    source: Optional[ErrorSource] = Query(None, description="Filter by error source"),
    correlation_id: Optional[str] = Query(None, description="Filter by correlation ID"),
    error_type: Optional[str] = Query(None, description="Filter by error type"),
    limit: int = Query(default=100, ge=1, le=1000, description="Page size limit"),
    offset: int = Query(default=0, ge=0, description="Page offset"),
    service: ErrorEventService = Depends(get_error_event_service),
) -> ErrorEventListResponse:
    """List error events."""
    query = ErrorEventQuery(
        level=level,
        source=source,
        correlation_id=correlation_id,
        error_type=error_type,
        limit=limit,
        offset=offset,
    )
    
    events = await service.list_error_events(query)
    total = await service.count_error_events(query)
    
    return ErrorEventListResponse(
        events=[_to_error_event_response(event) for event in events],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/stats",
    response_model=ErrorStatsResponse,
    summary="Get error statistics",
    description="Get aggregated error statistics.",
)
async def get_error_stats(
    hours: int = Query(default=24, ge=1, le=168, description="Time window in hours"),
    service: ErrorEventService = Depends(get_error_event_service),
) -> ErrorStatsResponse:
    """Get error statistics."""
    stats = await service.get_error_stats(hours=hours)
    
    return ErrorStatsResponse(
        total_count=stats.total_count,
        recent_count=stats.recent_count,
        by_level=stats.by_level,
        by_source=stats.by_source,
        by_error_type=stats.by_error_type,
    )


@router.get(
    "/{event_id}",
    response_model=ErrorEventResponse,
    summary="Get error event",
    description="Retrieve a specific error event by ID.",
)
async def get_error_event(
    event_id: str,
    service: ErrorEventService = Depends(get_error_event_service),
) -> ErrorEventResponse:
    """Get error event by ID."""
    event = await service.get_error_event_by_id(event_id)
    if not event:
        from opti.core.errors import NotFoundError
        raise NotFoundError("Error event not found", {"event_id": event_id})
    
    return _to_error_event_response(event)


@router.get(
    "/correlation/{correlation_id}",
    response_model=ErrorEventListResponse,
    summary="Get correlated errors",
    description="Retrieve all errors with the same correlation ID.",
)
async def get_correlated_errors(
    correlation_id: str,
    service: ErrorEventService = Depends(get_error_event_service),
) -> ErrorEventListResponse:
    """Get correlated errors."""
    events = await service.find_correlated_errors(correlation_id)
    
    return ErrorEventListResponse(
        events=[_to_error_event_response(event) for event in events],
        total=len(events),
        limit=len(events),
        offset=0,
    )
