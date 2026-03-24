"""Suggestion domain models."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum


class SuggestionType(str, Enum):
    TASK = "task"
    CALENDAR_SLOT = "calendar_slot"
    PRIORITY_RECOMMENDATION = "priority_recommendation"
    DEADLINE_REMINDER = "deadline_reminder"


class SuggestionStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class SuggestionPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class Suggestion:
    """Suggestion domain model."""
    
    id: str
    type: SuggestionType
    title: str
    description: Optional[str]
    priority: SuggestionPriority
    source_data: Optional[Dict[str, Any]]
    status: SuggestionStatus
    created_at: datetime
    updated_at: datetime
    
    def accept(self) -> None:
        """Mark suggestion as accepted."""
        self.status = SuggestionStatus.ACCEPTED
        self.updated_at = datetime.now()
    
    def reject(self) -> None:
        """Mark suggestion as rejected."""
        self.status = SuggestionStatus.REJECTED
        self.updated_at = datetime.now()
    
    def is_actionable(self) -> bool:
        """Check if suggestion can be acted upon."""
        return self.status == SuggestionStatus.PENDING