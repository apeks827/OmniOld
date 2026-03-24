"""
API Router

Mounts all API routes for the application.
"""
from fastapi import APIRouter

from .health import router as health_router
from .v1.tasks import router as tasks_router
from .v1.calendar import router as calendar_router
from .v1.settings import router as settings_router


def get_api_router() -> APIRouter:
    """Create and configure the main API router."""
    api_router = APIRouter(prefix="/api/v1")
    
    # Mount individual domain routers
    api_router.include_router(tasks_router)
    api_router.include_router(calendar_router)
    api_router.include_router(settings_router)
    
    return api_router


# Main API router instance
router = get_api_router()


# Include health router at the root level
def get_root_router() -> APIRouter:
    """Get the root router with health endpoints."""
    root_router = APIRouter()
    root_router.include_router(health_router)
    return root_router