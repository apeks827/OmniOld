"""Inbox domain models."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum


class InboxItemStatus(str, Enum):
    """Status of an inbox item through its lifecycle."""
    CAPTURED = "captured"           # Raw text captured
    ENRICHING = "enriching"         # Currently being analyzed/enriched
    ENRICHED = "enriched"           # Enrichment complete
    MATERIALIZED = "materialized"   # Converted to actual domain object (task, event, etc.)
    AUTO_MATERIALIZED = "auto_materialized"  # Automatically materialized via high-confidence LLM
    DISCARDED = "discarded"         # Permanently discarded, should not appear in lists
    FAILED = "failed"               # Processing failed


@dataclass
class InboxItem:
    """Inbox item domain model representing a captured task."""

    id: str
    text: str
    source: str
    status: InboxItemStatus
    task_draft_json: Optional[str] = None  # JSON string containing draft task data after enrichment
    created_at: datetime = None
    updated_at: datetime = None
    external_id: Optional[str] = None
    sync_status: Optional[str] = 'not_synced'
    last_sync_at: Optional[datetime] = None
    sync_error: Optional[str] = None
    sync_direction: Optional[str] = 'from_external'
    operator_source_ref: Optional[str] = None
    operator_idempotency_key: Optional[str] = None
    operator_actor_json: Optional[str] = None

    def __post_init__(self):
        """Set default values for datetime fields if not provided."""
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = datetime.now()

    def mark_enriching(self) -> None:
        """Mark the item as currently being enriched."""
        self.status = InboxItemStatus.ENRICHING
        self.updated_at = datetime.now()

    def mark_enriched(self, task_draft: Optional[dict] = None) -> None:
        """Mark the item as enriched with optional task draft data."""
        self.status = InboxItemStatus.ENRICHED
        if task_draft is not None:
            import json
            self.task_draft_json = json.dumps(task_draft)
        self.updated_at = datetime.now()

    def mark_materialized(self, is_auto: bool = False) -> None:
        """Mark the item as materialized (converted to actual domain object)."""
        self.status = InboxItemStatus.AUTO_MATERIALIZED if is_auto else InboxItemStatus.MATERIALIZED
        self.updated_at = datetime.now()

    def mark_failed(self) -> None:
        """Mark the item as failed processing."""
        self.status = InboxItemStatus.FAILED
        self.updated_at = datetime.now()
