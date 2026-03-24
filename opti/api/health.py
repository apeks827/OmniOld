"""Health check API endpoint."""

from fastapi import APIRouter
from pydantic import BaseModel

from opti.core.config import settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    app_name: str


@router.get("/health", response_model=HealthResponse, summary="Health check")
async def get_health() -> HealthResponse:
    """Get application health status."""
    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        app_name=settings.app_name,
    )