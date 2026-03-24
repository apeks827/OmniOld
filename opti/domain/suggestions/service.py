"""Service layer for suggestions."""
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from .models import Suggestion, SuggestionCreate, SuggestionStatus
from .repository import SuggestionRepository
from ...shared.logging import get_logger

logger = get_logger(__name__)


class SuggestionService:
    """Service for managing suggestions."""
    
    def __init__(self, repository: SuggestionRepository):
        self.repository = repository
    
    async def create_suggestion(
        self,
        user_id: str,
        suggestion_data: SuggestionCreate,
    ) -> Suggestion:
        """Create a new suggestion."""
        suggestion = Suggestion(
            user_id=user_id,
            trigger_context=suggestion_data.trigger_context,
            suggested_task=suggestion_data.suggested_task,
            suggested_slot=suggestion_data.suggested_slot,
            reasoning=suggestion_data.reasoning,
            confidence=suggestion_data.confidence,
            expires_at=suggestion_data.expires_at,
            metadata=suggestion_data.metadata,
        )
        
        return await self.repository.create(suggestion)
    
    async def get_suggestion(
        self,
        suggestion_id: str,
        user_id: str,
    ) -> Optional[Suggestion]:
        """Get a suggestion by ID."""
        return await self.repository.get_by_id(suggestion_id, user_id)
    
    async def list_suggestions(
        self,
        user_id: str,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Suggestion]:
        """List suggestions for a user."""
        # First expire old pending suggestions
        await self.repository.expire_old_suggestions(user_id)
        
        return await self.repository.list_by_user(
            user_id=user_id,
            status=status,
            limit=limit,
            offset=offset,
        )
    
    async def accept_suggestion(
        self,
        suggestion_id: str,
        user_id: str,
        feedback: Optional[str] = None,
    ) -> Optional[Suggestion]:
        """Accept a suggestion."""
        suggestion = await self.repository.get_by_id(suggestion_id, user_id)
        
        if not suggestion:
            return None
        
        if suggestion.status != SuggestionStatus.PENDING:
            logger.warning(
                f"Cannot accept suggestion {suggestion_id}: status is {suggestion.status}"
            )
            return suggestion
        
        return await self.repository.update_status(
            suggestion_id=suggestion_id,
            user_id=user_id,
            status=SuggestionStatus.ACCEPTED,
            response_action="accepted",
        )
    
    async def reject_suggestion(
        self,
        suggestion_id: str,
        user_id: str,
        feedback: Optional[str] = None,
    ) -> Optional[Suggestion]:
        """Reject a suggestion."""
        suggestion = await self.repository.get_by_id(suggestion_id, user_id)
        
        if not suggestion:
            return None
        
        if suggestion.status != SuggestionStatus.PENDING:
            logger.warning(
                f"Cannot reject suggestion {suggestion_id}: status is {suggestion.status}"
            )
            return suggestion
        
        return await self.repository.update_status(
            suggestion_id=suggestion_id,
            user_id=user_id,
            status=SuggestionStatus.REJECTED,
            response_action="rejected",
        )
