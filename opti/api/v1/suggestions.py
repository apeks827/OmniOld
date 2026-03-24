"""Suggestions API router (HTTP only)."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status, HTTPException

from opti.api.deps import get_suggestion_service
from opti.domains.suggestions.models import Suggestion, SuggestionType, SuggestionStatus, SuggestionPriority
from opti.domains.suggestions.schemas import SuggestionCreate, SuggestionListResponse, SuggestionResponse, SuggestionUpdate
from opti.domains.suggestions.service import SuggestionService

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


def _to_suggestion_response(suggestion: Suggestion) -> SuggestionResponse:
    return SuggestionResponse(
        id=suggestion.id,
        type=suggestion.type,
        title=suggestion.title,
        description=suggestion.description,
        priority=suggestion.priority,
        source_data=suggestion.source_data,
        status=suggestion.status,
        created_at=suggestion.created_at,
        updated_at=suggestion.updated_at,
    )


@router.get(
    "", 
    response_model=SuggestionListResponse,
    summary="List suggestions",
    description="Retrieve a paginated list of suggestions with optional filtering by status and type.",
    responses={
        200: {"description": "Successful suggestion list response"},
        422: {"description": "Invalid query parameters"}
    }
)
async def list_suggestions(
    status: Optional[SuggestionStatus] = Query(
        None, 
        description="Filter suggestions by status",
        examples=["pending", "accepted", "rejected"]
    ),
    type: Optional[SuggestionType] = Query(
        None, 
        description="Filter suggestions by type",
        examples=["task", "calendar_slot"]
    ),
    limit: int = Query(default=100, ge=1, le=1000, description="Page size limit (1-1000)"),
    offset: int = Query(default=0, ge=0, description="Page offset (0-based)"),
    service: SuggestionService = Depends(get_suggestion_service),
) -> SuggestionListResponse:
    """Get paginated list of suggestions."""
    suggestions, total = await service.get_suggestions(
        status=status, type=type, limit=limit, offset=offset
    )
    return SuggestionListResponse(
        suggestions=[_to_suggestion_response(suggestion) for suggestion in suggestions],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "", 
    response_model=SuggestionResponse, 
    status_code=status.HTTP_201_CREATED,
    summary="Create suggestion",
    description="Create a new suggestion with the provided details.",
    responses={
        201: {"description": "Suggestion created successfully"},
        422: {"description": "Invalid suggestion data"}
    }
)
async def create_suggestion(
    payload: SuggestionCreate,
    service: SuggestionService = Depends(get_suggestion_service),
) -> SuggestionResponse:
    """Create a new suggestion."""
    suggestion = await service.create_suggestion(
        type=payload.type,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        source_data=payload.source_data,
        status=payload.status,
    )
    return _to_suggestion_response(suggestion)


@router.get(
    "/{suggestion_id}", 
    response_model=SuggestionResponse,
    summary="Get suggestion",
    description="Retrieve a specific suggestion by ID.",
    responses={
        200: {"description": "Suggestion found"},
        404: {"description": "Suggestion not found"}
    }
)
async def get_suggestion(
    suggestion_id: str,
    service: SuggestionService = Depends(get_suggestion_service),
) -> SuggestionResponse:
    """Get suggestion by ID."""
    try:
        suggestion = await service.get_suggestion(suggestion_id)
        return _to_suggestion_response(suggestion)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.patch(
    "/{suggestion_id}", 
    response_model=SuggestionResponse,
    summary="Update suggestion",
    description="Update specific fields of a suggestion.",
    responses={
        200: {"description": "Suggestion updated successfully"},
        404: {"description": "Suggestion not found"},
        422: {"description": "Invalid update data"}
    }
)
async def update_suggestion(
    suggestion_id: str,
    payload: SuggestionUpdate,
    service: SuggestionService = Depends(get_suggestion_service),
) -> SuggestionResponse:
    """Update suggestion fields."""
    try:
        suggestion = await service.update_suggestion(
            suggestion_id=suggestion_id,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            status=payload.status,
        )
        return _to_suggestion_response(suggestion)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/{suggestion_id}/accept", 
    response_model=SuggestionResponse,
    summary="Accept suggestion",
    description="Mark a suggestion as accepted.",
    responses={
        200: {"description": "Suggestion accepted successfully"},
        400: {"description": "Suggestion cannot be accepted"},
        404: {"description": "Suggestion not found"}
    }
)
async def accept_suggestion(
    suggestion_id: str,
    service: SuggestionService = Depends(get_suggestion_service),
) -> SuggestionResponse:
    """Accept suggestion."""
    try:
        suggestion = await service.accept_suggestion(suggestion_id)
        return _to_suggestion_response(suggestion)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/{suggestion_id}/reject", 
    response_model=SuggestionResponse,
    summary="Reject suggestion",
    description="Mark a suggestion as rejected.",
    responses={
        200: {"description": "Suggestion rejected successfully"},
        400: {"description": "Suggestion cannot be rejected"},
        404: {"description": "Suggestion not found"}
    }
)
async def reject_suggestion(
    suggestion_id: str,
    service: SuggestionService = Depends(get_suggestion_service),
) -> SuggestionResponse:
    """Reject suggestion."""
    try:
        suggestion = await service.reject_suggestion(suggestion_id)
        return _to_suggestion_response(suggestion)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


@router.delete(
    "/{suggestion_id}", 
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete suggestion",
    description="Permanently delete a suggestion by ID.",
    responses={
        204: {"description": "Suggestion deleted successfully"},
        404: {"description": "Suggestion not found"}
    }
)
async def delete_suggestion(
    suggestion_id: str,
    service: SuggestionService = Depends(get_suggestion_service),
) -> Response:
    """Delete suggestion by ID."""
    try:
        await service.delete_suggestion(suggestion_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))