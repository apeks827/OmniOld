"""Orchestration API router - read-only visibility endpoints."""

from typing import Optional
from fastapi import APIRouter, Depends, Query, status

from opti.api.deps import get_orchestration_repository
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.orchestration.presenters import (
    OrchestrationStatusResponse,
    OrchestrationRunListResponse,
    OrchestrationRunDetailResponse,
    present_latest_status,
    present_run_list,
    present_run_detail,
)

router = APIRouter(prefix="/orchestration", tags=["orchestration"])


@router.get(
    "/status",
    response_model=OrchestrationStatusResponse,
    summary="Get latest orchestration status",
    description="Retrieve the latest orchestration run status for the status card.",
    responses={
        200: {"description": "Latest status summary"},
    }
)
async def get_orchestration_status(
    repository: OrchestrationRepository = Depends(get_orchestration_repository),
) -> OrchestrationStatusResponse:
    """Get latest orchestration status summary."""
    return await present_latest_status(repository)


@router.get(
    "/runs",
    response_model=OrchestrationRunListResponse,
    summary="List recent orchestration runs",
    description="Retrieve paginated list of recent orchestration runs.",
    responses={
        200: {"description": "Paginated run list"},
        422: {"description": "Invalid query parameters"}
    }
)
async def list_orchestration_runs(
    limit: int = Query(default=20, ge=1, le=100, description="Page size limit (1-100)"),
    offset: int = Query(default=0, ge=0, description="Page offset (0-based)"),
    status: Optional[str] = Query(None, description="Filter by status"),
    repository: OrchestrationRepository = Depends(get_orchestration_repository),
) -> OrchestrationRunListResponse:
    """List recent orchestration runs."""
    return await present_run_list(repository, limit=limit, offset=offset, status_filter=status)


@router.get(
    "/runs/{run_id}",
    response_model=OrchestrationRunDetailResponse,
    summary="Get orchestration run detail",
    description="Retrieve detailed information about a specific orchestration run including all steps.",
    responses={
        200: {"description": "Run detail with steps"},
        404: {"description": "Run not found"}
    }
)
async def get_orchestration_run(
    run_id: str,
    repository: OrchestrationRepository = Depends(get_orchestration_repository),
) -> OrchestrationRunDetailResponse:
    """Get detailed orchestration run information."""
    return await present_run_detail(repository, run_id)
