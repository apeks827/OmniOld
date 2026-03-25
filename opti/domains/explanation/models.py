"""Explanation domain models."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
from enum import Enum


class PrimaryBottleneck(str, Enum):
    """Primary bottlenecks that can prevent clean day execution."""
    CAPACITY_MISMATCH = "capacity_mismatch"          # Planned too much for available capacity
    SWITCHING_OVERLOAD = "switching_overload"        # Too much context switching
    ADMIN_LEAKAGE = "admin_leakage"                  # Administrative tasks took too much time
    ENERGY_DIP = "energy_dip"                        # Low energy affected execution
    UNEXPECTED_EVENTS = "unexpected_events"          # Unplanned events disrupted the day
    FOCUS_FRAGMENTATION = "focus_fragmentation"      # Unable to maintain focus on deep work
    PROCRASTINATION = "procrastination"              # Delayed starting or completing tasks
    TECHNICAL_BLOCKS = "technical_blocks"            # Technical issues blocked progress


@dataclass
class DayExecutionExplanation:
    """Domain model for explaining why a day didn't close cleanly."""
    
    day_key: str  # Format: YYYY-MM-DD
    summary_text: str
    primary_bottleneck: PrimaryBottleneck
    contributing_factors: List[str]
    adaptation_suggestions: List[str]
    evidence_refs: List[str]  # References to persisted artifacts (task IDs, review IDs, etc.)
    created_at: datetime = None

    def __post_init__(self):
        """Set default values for datetime fields if not provided."""
        if self.created_at is None:
            self.created_at = datetime.now()


@dataclass
class ReplanExplanation:
    """Domain model for explaining why a plan was changed."""
    
    replan_id: str
    plan_before_ref: str  # Reference to original plan
    plan_after_ref: str   # Reference to modified plan
    summary_text: str
    primary_reason: str
    evidence_refs: List[str]
    created_at: datetime = None

    def __post_init__(self):
        """Set default values for datetime fields if not provided."""
        if self.created_at is None:
            self.created_at = datetime.now()