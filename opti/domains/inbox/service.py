"""Inbox service (business rules only)."""

from typing import Optional, List
from datetime import datetime

from opti.domains.inbox.models import InboxItem, InboxItemStatus
from opti.domains.inbox.repository import InboxRepository
from opti.domains.tasks.models import Task, TaskPriority
from opti.core.errors import ValidationError
from opti.core.llm_service import LLMService
import json


class InboxService:
    """Service for inbox business logic."""

    def __init__(self, repository: InboxRepository, llm_service: LLMService = None) -> None:
        self.repository = repository
        self.llm_service = llm_service or LLMService()

    async def capture(
        self,
        text: str,
        source: str = "web_ui_capture"
    ) -> InboxItem:
        """Capture a new inbox item."""
        if not text or not text.strip():
            raise ValidationError("Inbox text cannot be empty.")
            
        return await self.repository.create_item(
            text=text,
            source=source
        )

    async def get_item(self, item_id: str) -> InboxItem:
        """Get an inbox item by its ID."""
        return await self.repository.get_item_by_id(item_id)

    async def enrich_item(self, item_id: str) -> InboxItem:
        """
        Enrich an inbox item with structured data.
        
        Transitions status: captured -> enriching -> enriched (or failed).
        """
        # Get the item
        item = await self.get_item(item_id)
        
        # Check current status
        if item.status != InboxItemStatus.CAPTURED:
             # Already enriched or in a different state, but let's allow re-enrichment from ENRICHED/FAILED
             # For Stage 2, let's keep it simple: only allow if in CAPTURED status.
             return item
             
        # Transition to enriching
        await self.repository.update_item(item_id, status=InboxItemStatus.ENRICHING.value)
        
        try:
            # Deterministic extraction logic (before LLM)
            deterministic_draft = self._extract_deterministic(item.text)
            
            # Bounded LLM extraction
            llm_draft = await self.llm_service.extract_task_draft(item.text)
            
            # Combine or fallback
            if llm_draft:
                # Prioritize LLM but overlay deterministic if needed (though LLM usually handles both)
                final_draft = {**deterministic_draft, **llm_draft}
                # Store the result
                item = await self.repository.update_item(
                    item_id, 
                    status=InboxItemStatus.ENRICHED.value,
                    task_draft_json=json.dumps(final_draft)
                )
            else:
                # LLM failed, fallback to deterministic or just the raw text
                item = await self.repository.update_item(
                    item_id,
                    status=InboxItemStatus.ENRICHED.value,
                    task_draft_json=json.dumps(deterministic_draft)
                )
            return item
        except Exception as e:
            # Handle failures gracefully
            await self.repository.update_item(item_id, status=InboxItemStatus.FAILED.value)
            # Re-raise or return the failed item? For now, return failed item.
            return await self.get_item(item_id)

    def _extract_deterministic(self, text: str) -> dict:
        """Extract information using simple rules."""
        draft = {
            "title": text.strip(),
            "description": None,
            "priority": "medium",
            "deadline_hint": None,
            "tags": [],
        }
        
        text_lower = text.lower()
        
        # Simple priority extraction
        if "urgent" in text_lower or "asap" in text_lower:
            draft["priority"] = "high"
            draft["tags"].append("urgent")
            
        # Simple date hints
        if "завтра" in text_lower or "tomorrow" in text_lower:
            draft["deadline_hint"] = "tomorrow"
        elif "сегодня" in text_lower or "today" in text_lower:
            draft["deadline_hint"] = "today"
            
        return draft

    async def list_items(
        self,
        status: Optional[InboxItemStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> tuple[List[InboxItem], int]:
        """Get list of inbox items and total count."""
        items = await self.repository.list_items(status, limit, offset)
        total = await self.repository.count_items(status)
        
        return items, total

    async def materialize_item(
        self,
        item_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[TaskPriority] = None,
        due_date: Optional[datetime] = None
    ) -> Task:
        """Convert an inbox item to a task and mark the inbox item as materialized."""
        # Get the inbox item
        inbox_item = await self.get_item(item_id)
        
        # Parse the task draft if available
        import json
        task_draft = {}
        if inbox_item.task_draft_json:
            try:
                task_draft = json.loads(inbox_item.task_draft_json)
            except json.JSONDecodeError:
                pass
        
        # Use provided overrides or fall back to draft or defaults
        final_title = title or task_draft.get('title') or inbox_item.text
        final_description = description or task_draft.get('description')
        
        # Handle priority with proper enum conversion
        final_priority = priority
        if not final_priority:
            draft_priority = task_draft.get('priority')
            if draft_priority:
                # Convert string to enum if needed
                if isinstance(draft_priority, str):
                    try:
                        final_priority = TaskPriority(draft_priority.lower())
                    except (ValueError, AttributeError):
                        final_priority = TaskPriority.MEDIUM
                elif isinstance(draft_priority, TaskPriority):
                    final_priority = draft_priority
                else:
                    final_priority = TaskPriority.MEDIUM
            else:
                final_priority = TaskPriority.MEDIUM
        
        # Handle due date - if provided by user, use that; otherwise parse from draft
        final_due_date = due_date
        if not final_due_date and task_draft.get('deadline_hint'):
            # Simple date parsing from hint
            from datetime import timedelta
            hint = task_draft['deadline_hint']
            if hint == 'today':
                final_due_date = datetime.now().replace(hour=23, minute=59, second=59)
            elif hint == 'tomorrow':
                final_due_date = (datetime.now() + timedelta(days=1)).replace(hour=23, minute=59, second=59)
        
        # Create the task using the task service
        from opti.domains.tasks.service import TaskService
        from opti.api.deps import get_task_repository
        
        # We need to create a temporary task service instance
        # In a real scenario, we might want to inject the task service
        # For now, we'll create it from the same connection
        conn = self.repository.connection
        task_repo = await get_task_repository(conn)
        task_service = TaskService(task_repo)
        
        task = await task_service.create_task(
            title=final_title,
            description=final_description,
            priority=final_priority,
            due_date=final_due_date,
            inbox_item_id=item_id  # Link the task to the inbox item
        )
        
        # Mark the inbox item as materialized
        await self.repository.update_item(item_id, status=InboxItemStatus.MATERIALIZED.value)
        
        return task
