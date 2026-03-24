"""Inbox service (business rules only)."""

from typing import Optional

from opti.domains.inbox.models import InboxItem
from opti.domains.inbox.repository import InboxRepository
from opti.core.errors import ValidationError


class InboxService:
    """Service for inbox business logic."""

    def __init__(self, repository: InboxRepository) -> None:
        self.repository = repository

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
