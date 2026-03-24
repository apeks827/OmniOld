"""Settings domain models (internal business objects only)."""

from datetime import datetime
from typing import Optional
from dataclasses import dataclass


@dataclass
class Setting:
    """Represents a user setting."""
    key: str
    value: str
    updated_at: datetime