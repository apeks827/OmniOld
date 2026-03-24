"""Suggestion domain service (business logic)."""

from typing import Optional, Tuple

from opti.domains.suggestions.models import Suggestion, SuggestionType, SuggestionStatus, SuggestionPriority
from opti.domains.suggestions.repository import SuggestionRepository


class SuggestionService:
    """Suggestion domain service."""

    def __init__(self, repository: SuggestionRepository):
        self.repository = repository

    async def create_suggestion(
        self,
        type: SuggestionType,
        title: str,
        description: Optional[str] = None,
        priority: SuggestionPriority = SuggestionPriority.MEDIUM,
        source_data: Optional[dict] = None,
        status: SuggestionStatus = SuggestionStatus.PENDING,
    ) -> Suggestion:
        """Create a new suggestion."""
        return await self.repository.create(
            type=type,
            title=title,
            description=description,
            priority=priority,
            source_data=source_data,
            status=status,
        )

    async def get_suggestion(self, suggestion_id: str) -> Suggestion:
        """Get suggestion by ID."""
        suggestion = await self.repository.get_by_id(suggestion_id)
        if not suggestion:
            raise ValueError(f"Suggestion not found: {suggestion_id}")
        return suggestion

    async def get_suggestions(
        self,
        status: Optional[SuggestionStatus] = None,
        type: Optional[SuggestionType] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[Suggestion], int]:
        """Get paginated list of suggestions."""
        return await self.repository.list_suggestions(
            status=status,
            type=type,
            limit=limit,
            offset=offset,
        )

    async def update_suggestion(
        self,
        suggestion_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[SuggestionPriority] = None,
        status: Optional[SuggestionStatus] = None,
    ) -> Suggestion:
        """Update suggestion fields."""
        suggestion = await self.repository.update(
            suggestion_id=suggestion_id,
            title=title,
            description=description,
            priority=priority,
            status=status,
        )
        if not suggestion:
            raise ValueError(f"Suggestion not found: {suggestion_id}")
        return suggestion

    async def accept_suggestion(self, suggestion_id: str) -> Suggestion:
        """Accept a suggestion."""
        suggestion = await self.get_suggestion(suggestion_id)
        if suggestion.status != SuggestionStatus.PENDING:
            raise ValueError(f"Cannot accept suggestion in status: {suggestion.status}")
        
        return await self.repository.update(
            suggestion_id=suggestion_id,
            status=SuggestionStatus.ACCEPTED,
        )

    async def reject_suggestion(self, suggestion_id: str) -> Suggestion:
        """Reject a suggestion."""
        suggestion = await self.get_suggestion(suggestion_id)
        if suggestion.status != SuggestionStatus.PENDING:
            raise ValueError(f"Cannot reject suggestion in status: {suggestion.status}")
        
        return await self.repository.update(
            suggestion_id=suggestion_id,
            status=SuggestionStatus.REJECTED,
        )

    async def delete_suggestion(self, suggestion_id: str) -> None:
        """Delete suggestion by ID."""
        deleted = await self.repository.delete(suggestion_id)
        if not deleted:
            raise ValueError(f"Suggestion not found: {suggestion_id}")