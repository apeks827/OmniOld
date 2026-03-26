"""Orchestration API router - read-only visibility endpoints."""

from typing import Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException
from pydantic import BaseModel

from opti.api.deps import get_orchestration_repository, get_orchestration_service
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.orchestration.service import OrchestrationService
from opti.domains.orchestration.pipeline_definitions import DAILY_PIPELINE
from opti.domains.orchestration.presenters import (
    OrchestrationStatusResponse,
    OrchestrationRunListResponse,
    OrchestrationRunStatsResponse,
    OrchestrationRunDetailResponse,
    present_latest_status,
    present_run_list,
    present_run_stats,
    present_run_detail,
)
from opti.core.errors import DatabaseError, NotFoundError

router = APIRouter(prefix="/orchestration", tags=["orchestration"])


class RetryRunRequest(BaseModel):
    force: bool = False


class RetryRunResponse(BaseModel):
    success: bool
    new_run_id: str
    message: str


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
    description="Retrieve paginated list of recent orchestration runs with filtering.",
    responses={
        200: {"description": "Paginated run list"},
        422: {"description": "Invalid query parameters"}
    }
)
async def list_orchestration_runs(
    limit: int = Query(default=20, ge=1, le=100, description="Page size limit (1-100)"),
    offset: int = Query(default=0, ge=0, description="Page offset (0-based)"),
    status: Optional[str] = Query(None, description="Filter by status"),
    start_date: Optional[str] = Query(None, description="Filter by start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Filter by end date (YYYY-MM-DD)"),
    repository: OrchestrationRepository = Depends(get_orchestration_repository),
) -> OrchestrationRunListResponse:
    """List recent orchestration runs with filtering."""
    return await present_run_list(
        repository, 
        limit=limit, 
        offset=offset, 
        status_filter=status,
        from_date=start_date,
        to_date=end_date,
    )


@router.get(
    "/runs/stats",
    response_model=OrchestrationRunStatsResponse,
    summary="Get orchestration run statistics",
    description="Retrieve aggregated statistics for orchestration runs over a time period.",
    responses={
        200: {"description": "Run statistics"},
    }
)
async def get_orchestration_stats(
    days_back: int = Query(default=7, ge=1, le=90, description="Number of days to aggregate (1-90)"),
    repository: OrchestrationRepository = Depends(get_orchestration_repository),
) -> OrchestrationRunStatsResponse:
    """Get aggregated orchestration run statistics."""
    return await present_run_stats(repository, days_back=days_back)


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


@router.post(
    "/runs/{run_id}/retry",
    response_model=RetryRunResponse,
    summary="Retry a failed orchestration run",
    description="Create a new orchestration run for the same scope as a failed run.",
    responses={
        200: {"description": "Retry initiated successfully"},
        400: {"description": "Run cannot be retried (invalid state)"},
        404: {"description": "Run not found"},
        409: {"description": "Another run is already in progress for this scope"}
    }
)
async def retry_orchestration_run(
    run_id: str,
    request: RetryRunRequest,
    service: OrchestrationService = Depends(get_orchestration_service),
) -> RetryRunResponse:
    """Retry a failed orchestration run."""
    try:
        new_run = await service.retry_failed_run(run_id, DAILY_PIPELINE)
        return RetryRunResponse(
            success=True,
            new_run_id=new_run.run_id,
            message=f"Retry initiated for scope {new_run.scope_key}"
        )
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except DatabaseError as e:
        error_msg = str(e)
        if "Cannot retry run" in error_msg:
            raise HTTPException(status_code=400, detail=error_msg)
        elif "another run is in progress" in error_msg.lower():
            raise HTTPException(status_code=409, detail=error_msg)
        else:
            raise HTTPException(status_code=500, detail=error_msg)
