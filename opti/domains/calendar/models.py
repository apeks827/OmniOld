"""Calendar domain models (internal business objects only)."""

from datetime import datetime
from typing import Optional
from dataclasses import dataclass


@dataclass
class CalendarSlot:
    """Represents a time slot in the calendar."""
    id: str
    title: str
    description: Optional[str]
    start_time: datetime
    end_time: datetime
    location: Optional[str]
    all_day: bool
    created_at: datetime
    updated_at: datetime