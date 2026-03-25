"""Adaptive suggestions domain models (Phase 7)."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class BottleneckType(str, Enum):
    """Allowed bottleneck taxonomy."""
    CAPACITY_MISMATCH = "capacity_mismatch"
    FOCUS_FRAGMENTATION = "focus_fragmentation"
    UNEXPECTED_MEETINGS = "unexpected_meetings"
    LOW_ENERGY_AFTERNOON = "low_energy_afternoon"
    OVERESTIMATION = "overestimation"


class CandidateKind(str, Enum):
    """Allowed adaptation candidate taxonomy."""
    REDUCE_SCOPE = "reduce_scope"
    SCHEDULE_BUFFER = "schedule_buffer"
    INCREASE_ENERGY = "increase_energy"
    DELEGATE_TASK = "delegate_task"
    CREATE_MIN_VIABLE_VERSION = "create_min_viable_version"


class SuggestionStatus(str, Enum):
    """Lifecycle status for suggestions and candidates."""
    PENDING = "pending"
    ACCEPTED = "accepted"
    DISMISSED = "dismissed"


class TaskPriority(str, Enum):
    """Simple task priority."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class DailyReview(BaseModel):
    """Foundation for a daily review row."""
    id: str
    date: str  # YYYY-MM-DD
    summary_text: str
    primary_bottleneck: BottleneckType
    contributing_factors: List[BottleneckType] = Field(default_factory=list)
    evidence_refs: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)


class AdaptationCandidate(BaseModel):
    """A proposed adaptation for the plan or style."""
    id: str
    review_id: str
    candidate_kind: CandidateKind
    target_ref: Optional[str] = None
    proposed_change: str
    reason_summary: str
    status: SuggestionStatus = SuggestionStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)


class TaskCandidate(BaseModel):
    """A proposed new task discovered during review."""
    id: str
    review_id: str
    text: str
    priority: TaskPriority = TaskPriority.MEDIUM
    reason_summary: str
    status: SuggestionStatus = SuggestionStatus.PENDING
    materialized_task_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)


class MaterializedTaskCandidateResult(BaseModel):
    """Result of explicitly accepting/materializing a task candidate."""

    candidate: TaskCandidate
    task_id: str
    task_created: bool
