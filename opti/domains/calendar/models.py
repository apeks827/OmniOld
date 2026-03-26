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
    external_id: Optional[str] = None
    sync_status: Optional[str] = 'not_synced'
    last_sync_at: Optional[datetime] = None
    sync_error: Optional[str] = None
    sync_direction: Optional[str] = 'bidirectional'
    read_only: bool = False

    @property
    def is_imported_from_apple(self) -> bool:
        """Check if this slot was imported from Apple Calendar."""
        return self.sync_direction == 'from_external' or self.read_only

    def validate_writable(self) -> None:
        """Ensure slot can be modified."""
        if self.is_imported_from_apple:
            raise ValueError("Imported Apple Calendar slots are read-only")

    def __post_init__(self):
        """Set read_only based on sync_direction for imported slots."""
        if self.sync_direction == 'from_external':
            self.read_only = True

        # Normalize sync_direction values from docs/DB variations
        if self.sync_direction == 'readonly':
            self.sync_direction = 'from_external'
            self.read_only = True

        if self.sync_direction is None:
            self.sync_direction = 'bidirectional'