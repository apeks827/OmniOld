"""Main API router."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from opti.api.deps import require_auth_or_local_bypass
from opti.api.health import router as health_router
from opti.api.v1.auth import router as auth_router
from opti.api.v1.calendar import router as calendar_router
from opti.api.v1.calendar_sync import router as calendar_sync_router
from opti.api.v1.errors import router as errors_router
from opti.api.v1.explanation import router as explanation_router
from opti.api.v1.inbox import router as inbox_router
from opti.api.v1.inbox_sync import router as inbox_sync_router
from opti.api.v1.notifications import router as notifications_router
from opti.api.v1.operator import router as operator_router
from opti.api.v1.orchestration import router as orchestration_router
from opti.api.v1.settings import router as settings_router
from opti.api.v1.suggestions import router as suggestions_router
from opti.api.v1.sync import router as sync_router
from opti.api.v1.tasks import router as tasks_router
from opti.core.db import get_db
from opti.core.errors import AppError, error_to_dict
from opti.core.logging import get_correlation_id, get_logger, log_exception
from opti.domains.error_events.models import ErrorLevel
from opti.domains.error_events.repository import ErrorEventRepository
from opti.domains.error_events.service import ErrorEventService

logger = get_logger(__name__)

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)

protected_v1_router = APIRouter(prefix="", dependencies=[Depends(require_auth_or_local_bypass)])
protected_v1_router.include_router(tasks_router)
protected_v1_router.include_router(calendar_router)
protected_v1_router.include_router(settings_router)
protected_v1_router.include_router(suggestions_router)
protected_v1_router.include_router(inbox_router)
protected_v1_router.include_router(explanation_router)
protected_v1_router.include_router(orchestration_router)
protected_v1_router.include_router(notifications_router)
protected_v1_router.include_router(errors_router)
protected_v1_router.include_router(sync_router)
protected_v1_router.include_router(calendar_sync_router)
protected_v1_router.include_router(operator_router)
protected_v1_router.include_router(inbox_sync_router)

api_router.include_router(protected_v1_router)


def get_request_log_context(request: Request) -> dict[str, Any]:
    """Build structured context for request-scoped error logging."""
    return {
        "path": str(request.url.path),
        "method": request.method,
        "query_params": dict(request.query_params),
        "correlation_id": getattr(request.state, "correlation_id", None) or get_correlation_id(),
    }


async def _get_error_event_service() -> ErrorEventService | None:
    """Get error event service from global DB if available."""
    try:
        db = get_db()
        connection = db.get_connection()
        return ErrorEventService(ErrorEventRepository(connection))
    except Exception:
        return None


async def _persist_app_error(request: Request, exc: AppError) -> None:
    """Persist known application errors to unified error storage."""
    service = await _get_error_event_service()
    if service is None:
        return

    try:
        await service.capture_backend_app_error(
            error_code=exc.code,
            message=exc.message,
            context={
                **get_request_log_context(request),
                "status_code": exc.status_code,
                "details": dict(exc.details),
            },
            correlation_id=getattr(request.state, "correlation_id", None) or get_correlation_id(),
            level=ErrorLevel.WARNING if exc.status_code < 500 else ErrorLevel.ERROR,
        )
    except Exception:
        logger.exception("Failed to persist application error event")


async def _persist_unexpected_error(request: Request, exc: Exception) -> None:
    """Persist unexpected exceptions to unified error storage."""
    service = await _get_error_event_service()
    if service is None:
        return

    try:
        await service.capture_backend_unexpected_error(
            exc=exc,
            context=get_request_log_context(request),
            correlation_id=getattr(request.state, "correlation_id", None) or get_correlation_id(),
        )
    except Exception:
        logger.exception("Failed to persist unexpected error event")


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """Handle known application errors safely."""
    correlation_id = getattr(request.state, "correlation_id", None) or get_correlation_id()
    context = {
        **get_request_log_context(request),
        "error_code": exc.code,
        "status_code": exc.status_code,
        "details": dict(exc.details),
    }

    logger.warning(
        "Application error: %s - %s",
        exc.code,
        exc.message,
        extra={"context": context},
    )

    await _persist_app_error(request, exc)

    response_body = error_to_dict(exc)
    response_body["details"] = {
        **response_body["details"],
        "correlation_id": correlation_id,
    }

    return JSONResponse(
        status_code=exc.status_code,
        content=response_body,
        headers={"X-Correlation-ID": correlation_id} if correlation_id else None,
    )


async def generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected errors without leaking internals to clients."""
    correlation_id = getattr(request.state, "correlation_id", None) or get_correlation_id()
    log_exception(
        logger,
        exc,
        message="Unexpected error during request",
        extra_context=get_request_log_context(request),
    )
    await _persist_unexpected_error(request, exc)
    return JSONResponse(
        status_code=500,
        content={
            "code": "internal_server_error",
            "message": "An unexpected error occurred",
            "details": {"correlation_id": correlation_id} if correlation_id else {},
        },
        headers={"X-Correlation-ID": correlation_id} if correlation_id else None,
    )


def log_route_exception(
    request: Request,
    exc: Exception,
    message: str,
    level: int = logging.ERROR,
    extra_context: dict[str, Any] | None = None,
) -> None:
    """Log route exception with request context and traceback."""
    context = get_request_log_context(request)
    if extra_context:
        context.update(extra_context)
    log_exception(logger, exc, message=message, level=level, extra_context=context)
