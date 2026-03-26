"""Main API router."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from opti.api.health import router as health_router
from opti.api.v1.tasks import router as tasks_router
from opti.api.v1.calendar import router as calendar_router
from opti.api.v1.settings import router as settings_router
from opti.api.v1.suggestions import router as suggestions_router
from opti.api.v1.inbox import router as inbox_router
from opti.api.v1.explanation import router as explanation_router
from opti.api.v1.orchestration import router as orchestration_router
from opti.core.errors import AppError, error_to_dict
from opti.core.logging import get_logger

logger = get_logger(__name__)

# Create main API router
api_router = APIRouter()

# Include health check router
api_router.include_router(health_router)

# Include v1 API routers
api_router.include_router(tasks_router)
api_router.include_router(calendar_router)
api_router.include_router(settings_router)
api_router.include_router(suggestions_router)
api_router.include_router(inbox_router)
api_router.include_router(explanation_router)
api_router.include_router(orchestration_router)


# Global exception handler for AppError
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """Handle application errors and convert to JSON response."""
    logger.warning(
        "Application error: %s - %s",
        exc.code,
        exc.message,
        extra={"details": exc.details}
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error_to_dict(exc),
    )


# Global exception handler for unexpected errors
async def generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected errors."""
    logger.error(
        "Unexpected error: %s",
        str(exc),
        exc_info=True
    )
    return JSONResponse(
        status_code=500,
        content={
            "code": "internal_server_error",
            "message": "An unexpected error occurred",
            "details": {},
        },
    )