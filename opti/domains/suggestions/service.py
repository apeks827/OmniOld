"""Suggestion domain service (business logic)."""

from typing import Optional, Tuple
from datetime import datetime

from opti.domains.suggestions.models import Suggestion, SuggestionType, SuggestionStatus, SuggestionPriority
from opti.domains.suggestions.repository import SuggestionRepository
from opti.domains.tasks.service import TaskService
from opti.domains.calendar.service import CalendarService
from opti.domains.tasks.models import TaskPriority as TaskPriorityEnum


class SuggestionService:
    """Suggestion domain service."""

    def __init__(
        self,
        repository: SuggestionRepository,
        task_service: TaskService,
        calendar_service: CalendarService,
    ):
        self.repository = repository
        self.task_service = task_service
        self.calendar_service = calendar_service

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
        """Accept a suggestion and create the corresponding task or calendar slot."""
        suggestion = await self.get_suggestion(suggestion_id)
        if suggestion.status != SuggestionStatus.PENDING:
            raise ValueError(f"Cannot accept suggestion in status: {suggestion.status}")
        
        # Create the appropriate entity based on suggestion type
        if suggestion.type == SuggestionType.TASK:
            # Map suggestion priority to task priority
            task_priority_map = {
                SuggestionPriority.LOW: TaskPriorityEnum.LOW,
                SuggestionPriority.MEDIUM: TaskPriorityEnum.MEDIUM,
                SuggestionPriority.HIGH: TaskPriorityEnum.HIGH,
                SuggestionPriority.URGENT: TaskPriorityEnum.URGENT,
            }
            
            # Create task using task service
            await self.task_service.create_task(
                title=suggestion.title,
                description=suggestion.description,
                priority=task_priority_map.get(suggestion.priority, TaskPriorityEnum.MEDIUM),
            )
        elif suggestion.type == SuggestionType.CALENDAR_SLOT:
            # Parse start and end times from source_data if available
            start_time = None
            end_time = None
            location = None
            
            if suggestion.source_data:
                import json
                from datetime import datetime
                
                # Extract datetime info from source_data
                start_str = suggestion.source_data.get('start_time')
                end_str = suggestion.source_data.get('end_time')
                location = suggestion.source_data.get('location')
                
                if start_str:
                    start_time = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
                if end_str:
                    end_time = datetime.fromisoformat(end_str.replace('Z', '+00:00'))
            
            # If we have valid datetime info, create calendar slot
            if start_time and end_time:
                await self.calendar_service.create_slot(
                    title=suggestion.title,
                    start_time=start_time,
                    end_time=end_time,
                    description=suggestion.description,
                    location=location
                )
            else:
                # If no datetime info, raise an error since we can't create a calendar slot without time
                raise ValueError(f"Cannot create calendar slot for suggestion {suggestion_id}: missing time information")
        
        # Update suggestion status to ACCEPTED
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