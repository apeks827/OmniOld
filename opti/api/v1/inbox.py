"""API endpoints for inbox operations."""

from fastapi import APIRouter, Depends, HTTPException, status
from opti.domains.inbox.schemas import InboxCaptureRequest, InboxCaptureResponse
from opti.domains.inbox.service import InboxService
from opti.api.deps import get_inbox_service
from opti.core.errors import ValidationError

router = APIRouter(prefix="/inbox", tags=["inbox"])

@router.post(
    "/capture",
    response_model=InboxCaptureResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Capture a new inbox item",
    description="Captures raw user text into the inbox for later processing.",
)
async def capture_inbox_item(
    request: InboxCaptureRequest,
    inbox_service: InboxService = Depends(get_inbox_service),
):
    """
    Capture a new inbox item from raw text.
    
    This endpoint is the primary entry point for all unstructured text captures.
    """
    try:
        item = await inbox_service.capture(
            text=request.text,
            source="web_ui_capture"
        )
        return InboxCaptureResponse(
            capture_id=item.id,
            status=item.status.value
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
            capture_id=item.id,
            status=item.status.value
        )
    except Exception as e:
        # Generic error handler for unexpected issues
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while enriching the inbox item.",
        )
