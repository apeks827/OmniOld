"""Inbox service (business rules only)."""

from typing import Optional

from opti.domains.inbox.models import InboxItem, InboxItemStatus
from opti.domains.inbox.repository import InboxRepository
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
