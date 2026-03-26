"""API endpoints for inbox operations."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
import logging
from opti.domains.inbox.models import InboxItem, InboxItemStatus
from opti.domains.inbox.schemas import (
    InboxCaptureRequest, 
    InboxCaptureResponse, 
    InboxItemResponse, 
    InboxListResponse, 
    MaterializeRequest, 
    MaterializeResponse,
    BulkDeleteRequest,
    BulkMaterializeRequest,
    BulkEnrichRequest,
    BulkDeleteResponse,
    BulkMaterializeResponse,
    BulkEnrichResponse
)
from opti.domains.inbox.service import InboxService
from opti.domains.tasks.repository import TaskRepository
from opti.api.deps import get_inbox_service, get_task_repository
from opti.core.errors import ValidationError

router = APIRouter(prefix="/inbox", tags=["inbox"])
logger = logging.getLogger(__name__)


def _to_inbox_item_response(item: InboxItem) -> InboxItemResponse:
    return InboxItemResponse(
        id=item.id,
        text=item.text,
        source=item.source,
        status=item.status.value,
        task_draft_json=item.task_draft_json,
        created_at=item.created_at,
        updated_at=item.updated_at
    )


@router.post(
    "/capture",
    response_model=InboxCaptureResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Capture a new inbox item",
    description="Captures raw user text into the inbox and triggers automatic enrichment.",
)
async def capture_inbox_item(
    request: InboxCaptureRequest,
    inbox_service: InboxService = Depends(get_inbox_service),
):
    """
    Capture a new inbox item from raw text.
    
    This endpoint is the primary entry point for all unstructured text captures.
    After capture, enrichment is triggered automatically.
    """
    try:
        # Capture the item
        item = await inbox_service.capture(
            text=request.text,
            source="web_ui_capture"
        )
        
        # Trigger enrichment immediately (Phase 7b requirement)
        try:
            await inbox_service.enrich_item(item.id)
        except Exception as enrich_error:
            # Log enrichment failure but don't fail the capture
            logger.error(f"Auto-enrichment failed for item {item.id}: {enrich_error}")
        
        # Return the item (status may have changed due to enrichment)
        updated_item = await inbox_service.get_item(item.id)
        return InboxCaptureResponse(
            id=updated_item.id,
            status=updated_item.status.value
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        # Generic error handler for unexpected issues
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while capturing the inbox item.",
        )


@router.get(
    "",
    response_model=InboxListResponse,
    summary="List inbox items",
    description="Retrieve a paginated list of inbox items with optional filtering by status.",
    responses={
        200: {"description": "Successful inbox list response"},
        422: {"description": "Invalid query parameters"}
    }
)
async def list_inbox_items(
    status: Optional[InboxItemStatus] = Query(
        None, 
        description="Filter inbox items by status",
        examples=["captured", "enriched"]
    ),
    limit: int = Query(default=100, ge=1, le=1000, description="Page size limit (1-1000)"),
    offset: int = Query(default=0, ge=0, description="Page offset (0-based)"),
    inbox_service: InboxService = Depends(get_inbox_service),
) -> InboxListResponse:
    """Get paginated list of inbox items."""
    items, total = await inbox_service.list_items(status=status, limit=limit, offset=offset)
    return InboxListResponse(
        items=[_to_inbox_item_response(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{item_id}", 
    response_model=InboxItemResponse,
    summary="Get inbox item",
    description="Retrieve a specific inbox item by ID.",
    responses={
        200: {"description": "Inbox item found"},
        404: {"description": "Inbox item not found"}
    }
)
async def get_inbox_item(
    item_id: str,
    inbox_service: InboxService = Depends(get_inbox_service),
) -> InboxItemResponse:
    """Get inbox item by ID."""
    item = await inbox_service.get_item(item_id)
    return _to_inbox_item_response(item)


@router.post(
    "/{item_id}/enrich",
    response_model=InboxCaptureResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Enrich an inbox item",
    description="Triggers enrichment of an existing inbox item.",
)
async def enrich_inbox_item(
    item_id: str,
    inbox_service: InboxService = Depends(get_inbox_service),
):
    """
    Enrich an existing inbox item with structured data.
    
    This endpoint triggers the enrichment process for an existing inbox item.
    """
    try:
        item = await inbox_service.enrich_item(item_id)
        return InboxCaptureResponse(
            id=item.id,
            status=item.status.value
        )
    except Exception as e:
        # Generic error handler for unexpected issues
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while enriching the inbox item.",
        )


@router.post(
    "/{item_id}/materialize",
    response_model=MaterializeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Materialize inbox item into task",
    description="Converts an enriched inbox item into a task and marks the inbox item as materialized.",
    responses={
        201: {"description": "Task created successfully from inbox item"},
        404: {"description": "Inbox item not found"},
        422: {"description": "Invalid materialize data"}
    }
)
async def materialize_inbox_item(
    item_id: str,
    request: MaterializeRequest,
    inbox_service: InboxService = Depends(get_inbox_service),
    task_repo: TaskRepository = Depends(get_task_repository),
) -> MaterializeResponse:
    """
    Materialize an inbox item into a task.
    
    This endpoint converts an enriched inbox item into a task using the provided overrides
    (or the enriched data if no overrides provided) and updates the inbox item status to materialized.
    """
    try:
        task = await inbox_service.materialize_item(
            item_id=item_id,
            title=request.title,
            description=request.description,
            priority=request.priority,
            due_date=request.due_date,
            estimated_duration_minutes=request.estimated_duration_minutes,
            is_auto_materialization=False  # Manual materialization via API
        )
        
        # Get updated inbox item to return correct status
        inbox_item = await inbox_service.get_item(item_id)
        
        return MaterializeResponse(
            task_id=task.id,
            inbox_item_id=item_id,
            status=inbox_item.status.value
        )
    except Exception as e:
        # Generic error handler for unexpected issues
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred while materializing the inbox item: {str(e)}",
        )


@router.patch(
    "/{item_id}/discard",
    response_model=InboxItemResponse,
    summary="Discard inbox item",
    description="Marks an inbox item as discarded so it no longer appears in default lists.",
    responses={
        200: {"description": "Inbox item discarded"},
        404: {"description": "Inbox item not found"}
    }
)
async def discard_inbox_item(
    item_id: str,
    inbox_service: InboxService = Depends(get_inbox_service),
) -> InboxItemResponse:
    """Discard an inbox item."""
    try:
        item = await inbox_service.discard_item(item_id)
        return _to_inbox_item_response(item)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred while discarding the inbox item: {str(e)}",
        )


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Permanently delete inbox item",
    description="Permanently deletes an inbox item from the database.",
    responses={
        204: {"description": "Inbox item deleted"},
        404: {"description": "Inbox item not found"}
    }
)
async def delete_inbox_item(
    item_id: str,
    inbox_service: InboxService = Depends(get_inbox_service),
):
    """Permanently delete an inbox item."""
    try:
        # For now, we'll just use discard as the primary way to "delete" from UI,
        # but let's provide a true DELETE too.
        await inbox_service.repository.connection.execute(
            "DELETE FROM inbox_items WHERE id = ?", (item_id,)
        )
        await inbox_service.repository.connection.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred while deleting the inbox item: {str(e)}",
        )


@router.post(
    "/bulk/delete",
    response_model=BulkDeleteResponse,
    summary="Delete multiple inbox items",
    description="Deletes multiple inbox items with partial failure handling."
)
async def bulk_delete_inbox_items(
    request: BulkDeleteRequest,
    inbox_service: InboxService = Depends(get_inbox_service),
) -> BulkDeleteResponse:
    """Delete multiple inbox items."""
    try:
        return await inbox_service.bulk_delete(request.item_ids)
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk delete failed: {str(e)}",
        )


@router.post(
    "/bulk/materialize",
    response_model=BulkMaterializeResponse,
    summary="Materialize multiple inbox items",
    description="Materializes multiple inbox items into tasks with partial failure handling."
)
async def bulk_materialize_inbox_items(
    request: BulkMaterializeRequest,
    inbox_service: InboxService = Depends(get_inbox_service),
) -> BulkMaterializeResponse:
    """Materialize multiple inbox items into tasks."""
    try:
        return await inbox_service.bulk_materialize(request.item_ids)
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk materialize failed: {str(e)}",
        )


@router.post(
    "/bulk/enrich",
    response_model=BulkEnrichResponse,
    summary="Re-enrich multiple inbox items",
    description="Re-enriches multiple inbox items with partial failure handling."
)
async def bulk_enrich_inbox_items(
    request: BulkEnrichRequest,
    inbox_service: InboxService = Depends(get_inbox_service),
) -> BulkEnrichResponse:
    """Re-enrich multiple inbox items."""
    try:
        return await inbox_service.bulk_enrich(request.item_ids)
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk enrich failed: {str(e)}",
        )


@router.post(
    "/bulk/materialize",
    response_model=BulkMaterializeResponse,
    summary="Materialize multiple inbox items",
    description="Materializes multiple inbox items into tasks with partial failure handling."
)
async def bulk_materialize_inbox_items(
    request: BulkMaterializeRequest,
    inbox_service: InboxService = Depends(get_inbox_service),
) -> BulkMaterializeResponse:
    """Materialize multiple inbox items into tasks."""
    try:
        return await inbox_service.bulk_materialize_items(request.ids)
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk materialize failed: {str(e)}",
        )


@router.post(
    "/bulk/enrich",
    response_model=BulkEnrichResponse,
    summary="Re-enrich multiple inbox items",
    description="Re-enriches multiple inbox items with partial failure handling."
)
async def bulk_enrich_inbox_items(
    request: BulkEnrichRequest,
    inbox_service: InboxService = Depends(get_inbox_service),
) -> BulkEnrichResponse:
    """Re-enrich multiple inbox items."""
    try:
        return await inbox_service.bulk_enrich_items(request.ids)
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk enrich failed: {str(e)}",
        )
