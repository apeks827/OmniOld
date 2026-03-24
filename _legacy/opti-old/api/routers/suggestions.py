"""API router for suggestions."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from ..deps import get_current_user_id, get_suggestion_agent, get_suggestion_service
from ...agents.suggestion_agent import SuggestionAgent
from ...domain.suggestions import Suggestion, SuggestionResponse, SuggestionService
from ...shared.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


@router.post("/generate", response_model=List[Suggestion])
async def generate_suggestions(
    max_suggestions: int = Query(default=3, ge=1, le=10),
    language: Optional[str] = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    agent: SuggestionAgent = Depends(get_suggestion_agent),
):
    """
    Generate new suggestions based on current tasks and calendar.
    
    Args:
        max_suggestions: Maximum number of suggestions to generate (1-10)
        language: Language for suggestions (ru/en, defaults to user preference)
        user_id: Current user ID (from auth)
        agent: Suggestion agent instance
        
    Returns:
        List of generated suggestions
    """
    try:
        suggestions = await agent.generate_suggestions(
            user_id=user_id,
            max_suggestions=max_suggestions,
            language=language,
        )
        return suggestions
    except Exception as e:
        logger.error(f"Failed to generate suggestions: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to generate suggestions")


@router.get("/", response_model=List[Suggestion])
async def list_suggestions(
    status: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user_id),
    service: SuggestionService = Depends(get_suggestion_service),
):
    """
    List suggestions for the current user.
    
    Args:
        status: Filter by status (pending/accepted/rejected/expired)
        limit: Maximum number of suggestions to return
        offset: Offset for pagination
        user_id: Current user ID (from auth)
        service: Suggestion service instance
        
    Returns:
        List of suggestions
    """
    try:
        suggestions = await service.list_suggestions(
            user_id=user_id,
            status=status,
            limit=limit,
            offset=offset,
        )
        return suggestions
    except Exception as e:
        logger.error(f"Failed to list suggestions: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to list suggestions")


@router.get("/{suggestion_id}", response_model=Suggestion)
async def get_suggestion(
    suggestion_id: str,
    user_id: str = Depends(get_current_user_id),
    service: SuggestionService = Depends(get_suggestion_service),
):
    """
    Get a specific suggestion by ID.
    
    Args:
        suggestion_id: Suggestion ID
        user_id: Current user ID (from auth)
        service: Suggestion service instance
        
    Returns:
        Suggestion details
    """
    suggestion = await service.get_suggestion(suggestion_id, user_id)
    
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    
    return suggestion


@router.post("/{suggestion_id}/accept", response_model=Suggestion)
async def accept_suggestion(
    suggestion_id: str,
    response: Optional[SuggestionResponse] = None,
    user_id: str = Depends(get_current_user_id),
    service: SuggestionService = Depends(get_suggestion_service),
):
    """
    Accept a suggestion.
    
    Args:
        suggestion_id: Suggestion ID
        response: Optional response with feedback
        user_id: Current user ID (from auth)
        service: Suggestion service instance
        
    Returns:
        Updated suggestion
    """
    feedback = response.feedback if response else None
    
    suggestion = await service.accept_suggestion(
        suggestion_id=suggestion_id,
        user_id=user_id,
        feedback=feedback,
    )
    
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    
    logger.info(f"User {user_id} accepted suggestion {suggestion_id}")
    return suggestion


@router.post("/{suggestion_id}/reject", response_model=Suggestion)
async def reject_suggestion(
    suggestion_id: str,
    response: Optional[SuggestionResponse] = None,
    user_id: str = Depends(get_current_user_id),
    service: SuggestionService = Depends(get_suggestion_service),
):
    """
    Reject a suggestion.
    
    Args:
        suggestion_id: Suggestion ID
        response: Optional response with feedback
        user_id: Current user ID (from auth)
        service: Suggestion service instance
        
    Returns:
        Updated suggestion
    """
    feedback = response.feedback if response else None
    
    suggestion = await service.reject_suggestion(
        suggestion_id=suggestion_id,
        user_id=user_id,
        feedback=feedback,
    )
    
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    
    logger.info(f"User {user_id} rejected suggestion {suggestion_id}")
    return suggestion
