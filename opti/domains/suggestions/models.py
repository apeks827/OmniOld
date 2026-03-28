"""Adaptive suggestions domain models (Phase 7)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class BottleneckType(str, Enum):
    """Allowed bottleneck taxonomy."""
    CAPACITY_MISMATCH = "capacity_mismatch"          # Planned too much for available capacity
    FOCUS_FRAGMENTATION = "focus_fragmentation"      # Unable to maintain focus on deep work
    UNEXPECTED_MEETINGS = "unexpected_meetings"      # Unplanned meetings disrupted the day
    LOW_ENERGY_AFTERNOON = "low_energy_afternoon"    # Low energy affected execution
    OVERESTIMATION = "overestimation"                # Tasks took longer than estimated
    SWITCHING_OVERLOAD = "switching_overload"        # Too much context switching
    ADMIN_LEAKAGE = "admin_leakage"                  # Administrative tasks took too much time
    UNEXPECTED_EVENTS = "unexpected_events"          # Unplanned events disrupted the day
    PROCRASTINATION = "procrastination"              # Delayed starting or completing tasks
    TECHNICAL_BLOCKS = "technical_blocks"            # Technical issues blocked progress


class CandidateKind(str, Enum):
    """Allowed adaptation candidate taxonomy."""
    REDUCE_SCOPE = "reduce_scope"
    SCHEDULE_BUFFER = "schedule_buffer"
    INCREASE_ENERGY = "increase_energy"
    DELEGATE_TASK = "delegate_task"
    CREATE_MIN_VIABLE_VERSION = "create_min_viable_version"
    TASK_TO_CALENDAR = "task_to_calendar"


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


class AdaptationActionType(str, Enum):
    """Supported deterministic adaptation action types."""
    CREATE_CALENDAR_SLOT = "create_calendar_slot"


class DailyReview(BaseModel):
    """Foundation for a daily review row."""
    id: str
    date: str  # YYYY-MM-DD
    summary_text: str
    primary_bottleneck: BottleneckType
    contributing_factors: List[BottleneckType] = Field(default_factory=list)
    evidence_refs: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    last_suggestions_generated_at: Optional[datetime] = None
    orchestration_run_id: Optional[str] = None


class AdaptationActionSpec(BaseModel):
    """Structured source-of-truth for deterministic adaptation application."""

    action_type: AdaptationActionType
    payload: Dict[str, Any] = Field(default_factory=dict)


class AppliedAdaptationResult(BaseModel):
    """Stored result of a concrete adaptation mutation."""

    entity_type: str
    entity_id: str
    payload: Dict[str, Any] = Field(default_factory=dict)


class AdaptationCandidate(BaseModel):
    """A proposed adaptation for the plan or style."""
    id: str
    review_id: str
    candidate_kind: CandidateKind
    target_ref: Optional[str] = None
    proposed_change: str
    reason_summary: str
    status: SuggestionStatus = SuggestionStatus.PENDING
    action_spec: Optional[AdaptationActionSpec] = None
    applied_entity_type: Optional[str] = None
    applied_entity_id: Optional[str] = None
    applied_result: Optional[AppliedAdaptationResult] = None
    applied_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.now)

    @property
    def is_materializable(self) -> bool:
        """Whether this candidate has a supported materialization path."""
        if self.candidate_kind == CandidateKind.REDUCE_SCOPE:
            return True
        if self.candidate_kind == CandidateKind.SCHEDULE_BUFFER:
            return True
        if self.action_spec is None:
            return False
        if self.action_spec.action_type != AdaptationActionType.CREATE_CALENDAR_SLOT:
            return False
        return True

    @property
    def can_accept(self) -> bool:
        """Whether this pending candidate should expose the Accept action in the UI/API."""
        return self.status == SuggestionStatus.PENDING and self.is_materializable


class TaskCandidate(BaseModel):
    """A proposed new task discovered during review."""
    id: str
    review_id: str
    text: str
    priority: TaskPriority = TaskPriority.MEDIUM
    reason_summary: str
    status: SuggestionStatus = SuggestionStatus.PENDING
    materialized_task_id: Optional[str] = None
    estimated_duration_minutes: Optional[int] = None
    tags: Optional[List[str]] = None
    placement_json: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=datetime.now)


class SimilarTaskInfo(BaseModel):
    """Information about a similar task detected during accept-time duplicate check."""
    id: str
    title: str
    created_at: datetime
    similarity_score: float


class DuplicateWarning(BaseModel):
    """Accept-time duplicate advisory (Stage 12 Phase 2)."""
    detected: bool
    similar_tasks: List[SimilarTaskInfo] = Field(default_factory=list)


class MaterializationOption(str, Enum):
    """Materialization options for day-aware acceptance (Stage 13 Phase 3)."""
    CREATE_TODAY = "create_today"
    CREATE_TOMORROW = "create_tomorrow"
    ATTACH_TO_TASK = "attach_to_task"


class DayContextWarning(BaseModel):
    """Day context warning for acceptance (Stage 13 Phase 3)."""
    detected: bool
    reason: str
    suggestion: str


class MaterializedTaskCandidateResult(BaseModel):
    """Result of explicitly accepting/materializing a task candidate."""

    candidate: TaskCandidate
    task_id: str
    task_created: bool
    duplicate_warning: Optional[DuplicateWarning] = None
    recommended_option: Optional[MaterializationOption] = None
    materialization_option: Optional[MaterializationOption] = None
    attachment_opportunities: List[AttachmentOpportunity] = Field(default_factory=list)
    day_context_warning: Optional[DayContextWarning] = None


class AttachmentType(str, Enum):
    """Types of attachment opportunities (Stage 13 Phase 2)."""
    ERRAND_BATCH = "errand_batch"
    RELATED_WORK = "related_work"
    EVENT_ATTACHED = "event_attached"


@dataclass
class AttachmentOpportunity:
    """A detected attachment opportunity for a task candidate."""
    candidate_id: str
    candidate_text: str
    attachment_type: AttachmentType
    confidence: float  # 0.0 - 1.0
    target_task_id: Optional[str] = None
    target_task_title: Optional[str] = None
    group_id: Optional[str] = None
    group_reason: Optional[str] = None
    reason: str = ""


class MaterializedAdaptationCandidateResult(BaseModel):
    """Result of explicitly accepting/materializing an adaptation candidate."""

    candidate: AdaptationCandidate
    applied_entity_type: str
    applied_entity_id: str
    applied_result: Dict[str, Any] = Field(default_factory=dict)
    mutation_applied: bool


class TaskCandidateGroup(BaseModel):
    """Grouping metadata for task candidates (Stage 13 Phase 4).

    Bounded behavior:
    - presentation/materialization aid only
    - no parent/subtask schema
    - no autonomous grouping actions beyond exposing metadata
    """
    group_id: str
    group_type: str  # errand_batch, related_work, event_attached
    candidate_ids: List[str]
    group_reason: str


class GroupAcceptedItem(BaseModel):
    """Single accepted candidate result in group acceptance."""
    candidate_id: str
    task_id: str


class GroupFailedItem(BaseModel):
    """Single failed candidate result in group acceptance."""
    candidate_id: str
    reason: str


class GroupAcceptanceResult(BaseModel):
    """Result of grouped acceptance operation (Stage 13 Phase 5 MVP)."""
    group_id: str
    accepted_count: int
    failed_count: int
    accepted: List[GroupAcceptedItem]
    failures: List[GroupFailedItem]
    shared_batch_tag: str
    duplicate_warnings: List[Dict[str, Any]] = Field(default_factory=list)
