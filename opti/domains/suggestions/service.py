"""Suggestion domain service for Phase 7 Adaptive Suggestions."""

import asyncio
import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

from pydantic import BaseModel, Field
from pydantic import ValidationError as PydanticValidationError

# In-memory lock for same-date generation coordination
# This is a simple monolith-appropriate solution for preventing concurrent
# generation races on the same date. For distributed deployments, this would
# need to be replaced with a database-level advisory lock or Redis-based lock.
_generation_locks: Dict[str, asyncio.Lock] = {}
_generation_locks_lock = asyncio.Lock()


@asynccontextmanager
async def _acquire_generation_lock(date: str):
    """
    Acquire a lock for generating suggestions for a specific date.
    
    This prevents concurrent generation requests for the same date from racing
    through delete -> regenerate -> persist, which could create duplicate or
    corrupted pending candidates.
    
    This is a bounded, request-level coordination mechanism appropriate for
    SQLite/monolith deployments. It does not require distributed infrastructure.
    """
    async with _generation_locks_lock:
        lock = _generation_locks.setdefault(date, asyncio.Lock())

    async with lock:
        yield

from opti.core.llm_service import LLMService
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.suggestions.day_context_service import DayContextService
from opti.domains.suggestions.deduplication_service import DeduplicationService
from opti.domains.suggestions.models import (
    AdaptationActionSpec,
    AdaptationActionType,
    AdaptationCandidate,
    BottleneckType,
    CandidateKind,
    DailyReview,
    TaskCandidate,
    TaskPriority,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.models import TaskStatus
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.scoring import calculate_scheduling_score


# Pydantic models for LLM payload validation
class ExecutionExplanation(BaseModel):
    """Execution explanation schema."""
    summary_text: str
    primary_bottleneck: BottleneckType
    contributing_factors: List[BottleneckType] = Field(default_factory=list)
    evidence_refs: List[str] = Field(default_factory=list)


class AdaptiveSuggestionsPayload(BaseModel):
    """Complete adaptive suggestions payload."""
    execution_explanation: ExecutionExplanation
    adaptation_candidates: List[dict] = Field(default_factory=list)
    task_candidates: List[dict] = Field(default_factory=list)


SYSTEM_PROMPT = """You are an execution analysis engine for a personal productivity system.

Analyze daily review evidence and return JSON with:
1. Primary execution bottleneck
2. Short explanation
3. 0-3 practical adaptation suggestions
4. 0-3 optional task candidates

**OUTPUT RULES:**
- JSON only, no markdown fences
- Match the schema exactly
- User language: {user_language} (ru or en)
- Natural text fields in user language
- Enum values in canonical English

**TAXONOMIES:**
Bottlenecks: capacity_mismatch, focus_fragmentation, unexpected_meetings, low_energy_afternoon, overestimation
Candidate kinds: reduce_scope, schedule_buffer, increase_energy, delegate_task, create_min_viable_version
Priorities: low, medium, high

**SCHEMA:**
{{
  "execution_explanation": {{
    "summary_text": "1-3 sentences in {user_language}",
    "primary_bottleneck": "enum",
    "contributing_factors": ["enum"],
    "evidence_refs": ["string"]
  }},
  "adaptation_candidates": [
    {{
      "candidate_kind": "enum",
      "target_ref": "string or null",
      "proposed_change": "concrete suggestion in {user_language}",
      "reason_summary": "short reason in {user_language}",
      "acceptance_required": true
    }}
  ],
  "task_candidates": [
    {{
      "text": "task title in {user_language}",
      "priority": "enum",
      "reason_summary": "short reason in {user_language}",
      "estimated_duration_minutes": integer or null  // NEW
    }}
  ]
}}

**RULES:**
- Be concrete and practical
- Suggest 0-3 adaptations max
- Suggest 0-3 tasks max
- Only use bottlenecks supported by evidence
- If suggesting a task, estimate duration in minutes (15-240 range typical)
- Duration is optional; omit if uncertain
"""

USER_PROMPT = """Analyze this daily review and return JSON.

Language: {user_language}
Date: {date}

Metrics:
{metrics_json}

Evidence:
{evidence_json}

Return JSON only.
"""


class PlanExplanationService:
    """Service for generating adaptive suggestions based on daily review evidence."""

    def __init__(
        self,
        suggestions_repo: SuggestionsRepository,
        task_repo: TaskRepository,
        calendar_repo: CalendarRepository,
        llm_service: Optional[LLMService] = None,
        dedup_service: Optional[DeduplicationService] = None,
        day_context_service: Optional[DayContextService] = None,
    ):
        self.suggestions_repo = suggestions_repo
        self.task_repo = task_repo
        self.calendar_repo = calendar_repo
        self.llm_service = llm_service or LLMService()
        self.dedup_service = dedup_service or DeduplicationService(self.llm_service)
        self.day_context_service = day_context_service or DayContextService()

    async def generate_for_review(
        self, target_date: str, user_language: str = "en", orchestration_run_id: Optional[str] = None
    ) -> AdaptiveSuggestionsPayload:
        """
        Main entry point for generating daily review suggestions.
        
        Args:
            target_date: Date in YYYY-MM-DD format
            user_language: "en" or "ru"
            orchestration_run_id: Optional orchestration run ID to associate with this generation
            
        Returns:
            AdaptiveSuggestionsPayload with explanation and candidates
        """
        async with _acquire_generation_lock(target_date):
            t_start = time.perf_counter()
            review_id = f"review_{target_date.replace('-', '_')}"

            # 1. Collect Metrics and Evidence
            t0 = time.perf_counter()
            metrics, evidence = await self._collect_evidence(target_date)
            logger.info(f"Collected evidence in {time.perf_counter()-t0:.3f}s")

            # 2. Assemble DayContext (Stage 13 Phase 1)
            t_day_context = time.perf_counter()
            day_context = await self._assemble_day_context_for_generation(target_date, evidence)
            if day_context:
                logger.info(
                    f"Day context assembled in {time.perf_counter()-t_day_context:.3f}s: "
                    f"workload_ratio={day_context.workload_ratio:.2f} "
                    f"rentability={day_context.rentability_status} "
                    f"remaining_free={day_context.remaining_free_minutes}min"
                )

            # 3. Try LLM
            t1 = time.perf_counter()
            payload = await self._try_llm_generation(
                review_id, target_date, user_language, metrics, evidence, day_context
            )
            logger.info(f"LLM generation attempt took {time.perf_counter()-t1:.3f}s, result={'success' if payload else 'fallback'}")

            # 4. Fallback to deterministic if LLM failed
            if not payload:
                t2 = time.perf_counter()
                payload = self._generate_deterministic_fallback(target_date, metrics, evidence, user_language)
                logger.info(f"Deterministic fallback took {time.perf_counter()-t2:.3f}s")

            # 5. Deduplicate candidates before persistence (Stage 12 Phase 1)
            t3 = time.perf_counter()
            payload = await self._deduplicate_payload_candidates(target_date, review_id, payload)
            logger.info(f"Deduplication took {time.perf_counter()-t3:.3f}s")

            # 6. Save results to Repository atomically
            t4 = time.perf_counter()
            await self._persist_suggestions(review_id, target_date, payload, orchestration_run_id)
            logger.info(f"Persisted suggestions in {time.perf_counter()-t4:.3f}s")

            logger.info(f"Total generation time: {time.perf_counter()-t_start:.3f}s")
            return payload

    async def _deduplicate_payload_candidates(
        self,
        target_date: str,
        review_id: str,
        payload: AdaptiveSuggestionsPayload,
    ) -> AdaptiveSuggestionsPayload:
        """Deduplicate task/adaptation candidates before persistence."""
        # Get existing tasks for target date (pending/in_progress only)
        all_tasks = await self.task_repo.list_tasks(limit=1000)
        target_dt = datetime.strptime(target_date, "%Y-%m-%d")
        next_dt = target_dt + timedelta(days=1)

        existing_tasks = [
            {
                "id": task.id,
                "title": task.title,
                "tags": task.tags,
            }
            for task in all_tasks
            if task.status in [TaskStatus.PENDING, TaskStatus.IN_PROGRESS]
            and task.created_at
            and target_dt <= task.created_at < next_dt
        ][:100]

        # Same-batch dedup within the current generation batch
        deduped_task_candidates = []
        seen_titles = []

        for candidate in payload.task_candidates:
            candidate_text = candidate.get("text", "")

            # Routine task exemption
            # Phase 1 practical fix: exempt if candidate is routine OR it matches an existing routine task
            if self.dedup_service.is_routine_exempt_match(candidate, existing_tasks):
                deduped_task_candidates.append(candidate)
                continue

            # Check same-batch duplicates
            is_batch_duplicate = False
            for seen_title in seen_titles:
                if self._are_titles_similar(candidate_text, seen_title):
                    logger.info(
                        "Suppressed duplicate within same batch: title=%r",
                        candidate_text,
                    )
                    is_batch_duplicate = True
                    break

            if not is_batch_duplicate:
                deduped_task_candidates.append(candidate)
                seen_titles.append(candidate_text)

        # Deduplicate against existing tasks
        filtered_task_candidates = await self.dedup_service.deduplicate_task_candidates(
            deduped_task_candidates,
            existing_tasks,
        )

        # Keep adaptation candidates unchanged for Phase 1
        # Design doc only specifies task candidate deduplication as blocking
        return AdaptiveSuggestionsPayload(
            execution_explanation=payload.execution_explanation,
            adaptation_candidates=payload.adaptation_candidates,
            task_candidates=filtered_task_candidates,
        )

    def _is_routine_task(self, tags: list[str]) -> bool:
        """Check if task should be exempt from dedup blocking."""
        tag_set = {tag.lower() for tag in tags if isinstance(tag, str)}
        return (
            tag_set == {"routine", "recurring"}
            or tag_set == {"daily"}
            or ("routine" in tag_set and "recurring" in tag_set)
            or "daily" in tag_set
        )

    def _are_titles_similar(self, title1: str, title2: str) -> bool:
        """Check if titles are similar enough for same-batch dedup."""
        normalized1 = self.dedup_service._normalize_text(title1)
        normalized2 = self.dedup_service._normalize_text(title2)

        if normalized1 == normalized2:
            return True

        tokens1 = self.dedup_service._tokenize(normalized1)
        tokens2 = self.dedup_service._tokenize(normalized2)
        overlap = self.dedup_service._calculate_token_overlap(tokens1, tokens2)

        return overlap > 0.8

    async def _collect_evidence(
        self, target_date: str
    ) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """Collect metrics and evidence from tasks and calendar."""
        dt_start = datetime.strptime(target_date, "%Y-%m-%d")
        dt_end = dt_start + timedelta(days=1)

        # Fetch tasks for the day
        all_tasks = await self.task_repo.list_tasks(limit=1000)
        day_tasks = [
            t for t in all_tasks
            if t.created_at and dt_start <= t.created_at < dt_end
        ]

        # Calculate basic metrics
        total = len(day_tasks)
        completed = [t for t in day_tasks if t.status == TaskStatus.COMPLETED]
        late = [t for t in day_tasks if t.is_overdue()]
        pending_tasks = [t for t in day_tasks if t.status == TaskStatus.PENDING]

        completion_rate = len(completed) / total if total > 0 else 1.0

        # Fetch calendar events for interruption detection
        calendar_slots = await self.calendar_repo.list_slots(
            start_date=dt_start, end_date=dt_end, limit=100
        )

        # Simple heuristic: count calendar events as potential interruptions
        interruptions_count = len(calendar_slots)

        total_estimated_work_minutes = sum(
            t.estimated_duration_minutes for t in pending_tasks
            if t.estimated_duration_minutes is not None
        )
        tasks_without_duration = sum(
            1 for t in pending_tasks if t.estimated_duration_minutes is None
        )

        now = datetime.now()
        remaining_minutes = max(0, int((dt_end - now).total_seconds() / 60)) if now < dt_end else 0
        calendar_duration_minutes = sum(
            max(0, int((slot.end_time - slot.start_time).total_seconds() / 60))
            for slot in calendar_slots
        )
        available_time_minutes = max(0, remaining_minutes - calendar_duration_minutes)
        workload_ratio = (
            total_estimated_work_minutes / available_time_minutes
            if available_time_minutes > 0
            else 0
        )

        # Build metrics dict
        metrics = {
            "completion_rate": completion_rate,
            "late_tasks": len(late),
            "deferred_tasks": 0,  # Would need tracking
            "carryover_tasks": 0,  # Would need tracking
            "interruptions_count": interruptions_count,
            "context_switch_count": 0,  # Would need tracking
            "morning_completion_rate": completion_rate,  # Simplified
            "afternoon_completion_rate": completion_rate,  # Simplified
            "total_estimated_work_minutes": total_estimated_work_minutes,
            "available_time_minutes": available_time_minutes,
            "workload_ratio": workload_ratio,
            "tasks_without_duration": tasks_without_duration,
        }

        scored_pending_tasks = [
            {
                "id": t.id,
                "title": t.title,
                "priority": t.priority.value,
                "due_date": t.due_date.isoformat() if t.due_date else None,
                "estimated_duration_minutes": t.estimated_duration_minutes,
                "scheduling_score": calculate_scheduling_score(t, now),
            }
            for t in pending_tasks
        ]
        scored_pending_tasks.sort(key=lambda item: item["scheduling_score"], reverse=True)

        # Find top scored tasks that might benefit from calendar slots
        high_score_threshold = 50  # Include strong high-priority tasks even without explicit due dates for MVP calendar suggestions
        high_scored_tasks = [
            task_data for task_data in scored_pending_tasks
            if task_data["scheduling_score"] >= high_score_threshold  # Use >= to include tasks at exactly threshold
        ]

        evidence = {
            "completed_tasks": [{"id": t.id, "title": t.title} for t in completed],
            "late_or_missed_tasks": [
                {"id": t.id, "title": t.title, "late": True} for t in late
            ],
            "schedule_disruptions": [
                {"id": s.id, "title": s.title} for s in calendar_slots
            ],
            "pending_tasks": [
                {
                    "id": t.id,
                    "title": t.title,
                    "estimated_duration_minutes": t.estimated_duration_minutes,
                }
                for t in pending_tasks
            ],
            "scored_pending_tasks": scored_pending_tasks[:10],
            "high_scored_pending_tasks": high_scored_tasks,
            "available_calendar_minutes": available_time_minutes,
        }

        return metrics, evidence

    async def _assemble_day_context_for_generation(
        self, target_date: str, evidence: dict
    ) -> Optional[Any]:
        """
        Assemble DayContext for Stage 13 Phase 1 generation enhancement.
        
        Returns None if assembly fails (non-blocking).
        """
        try:

            target_date_obj = datetime.strptime(target_date, "%Y-%m-%d").date()
            current_time = datetime.now()

            # Extract pending tasks from evidence
            pending_task_data = evidence.get("pending_tasks", [])

            # Reconstruct Task objects for DayContext (minimal reconstruction)
            from opti.domains.tasks.models import Task, TaskPriority, TaskStatus
            pending_tasks = []
            for task_data in pending_task_data:
                task = Task(
                    id=task_data["id"],
                    title=task_data["title"],
                    description=None,
                    status=TaskStatus.PENDING,
                    priority=TaskPriority.MEDIUM,
                    due_date=None,
                    completed_at=None,
                    created_at=current_time,
                    updated_at=current_time,
                    estimated_duration_minutes=task_data.get("estimated_duration_minutes"),
                )
                pending_tasks.append(task)

            # Get calendar slots from evidence
            calendar_slots = []
            # Calendar slots are already fetched in _collect_evidence, but not passed in evidence
            # We need to re-fetch them here for DayContext assembly
            dt_start = datetime.strptime(target_date, "%Y-%m-%d")
            dt_end = dt_start + timedelta(days=1)
            calendar_slots = await self.calendar_repo.list_slots(
                start_date=dt_start, end_date=dt_end, limit=100
            )

            # Assemble DayContext
            day_context = await self.day_context_service.assemble_day_context(
                target_date=target_date_obj,
                current_time=current_time,
                pending_tasks=pending_tasks,
                calendar_slots=calendar_slots,
            )

            return day_context

        except Exception as e:
            logger.warning(f"Day context assembly failed (non-blocking): {e}")
            return None

    async def _try_llm_generation(
        self,
        review_id: str,
        target_date: str,
        user_language: str,
        metrics: dict,
        evidence: dict,
        day_context: Optional[Any] = None,
    ) -> Optional[AdaptiveSuggestionsPayload]:
        """
        Attempt to generate suggestions using LLM.
        
        Returns None if LLM is unavailable or validation fails.
        """
        try:
            # Keep generation context honest: prefer overlap-safe DayContext workload data
            # and omit any DayContext field we cannot source truthfully.
            prompt_metrics = metrics.copy()
            enriched_evidence = evidence.copy()
            if day_context:
                prompt_metrics.pop("workload_ratio", None)
                enriched_evidence["day_context"] = {
                    "target_date": day_context.target_date.isoformat(),
                    "current_time": day_context.current_time.isoformat(),
                    "total_minutes_in_day": day_context.total_minutes_in_day,
                    "remaining_free_minutes": day_context.remaining_free_minutes,
                    "workload_ratio": round(day_context.workload_ratio, 2),
                    "rentability_status": day_context.rentability_status,
                    # high_priority_pending_count omitted: _assemble_day_context_for_generation
                    # reconstructs tasks with hardcoded MEDIUM priority, so this count is not truthful
                    "next_event": {
                        "title": day_context.next_event.title,
                        "start_time": day_context.next_event.start_time.isoformat(),
                    } if day_context.next_event else None,
                    "free_windows_count": len(day_context.free_windows),
                    "has_morning_free_time": day_context.has_morning_free_time,
                    "has_afternoon_free_time": day_context.has_afternoon_free_time,
                    "has_evening_free_time": day_context.has_evening_free_time,
                }

            sys_prompt = SYSTEM_PROMPT.format(user_language=user_language)
            usr_prompt = USER_PROMPT.format(
                user_language=user_language,
                review_id=review_id,
                date=target_date,
                metrics_json=json.dumps(prompt_metrics, ensure_ascii=False, indent=2),
                evidence_json=json.dumps(enriched_evidence, ensure_ascii=False, indent=2),
            )

            # Call LLMService for structured generation
            # Allow LLM to complete naturally - the UI will show in-progress state
            # Only fall back to deterministic if LLM explicitly fails or returns invalid output

            response_text = await self.llm_service.generate_suggestions_raw(sys_prompt, usr_prompt)
            if not response_text:
                return None

            payload_data = json.loads(response_text)
            return AdaptiveSuggestionsPayload.model_validate(payload_data)
        except (PydanticValidationError, json.JSONDecodeError, Exception) as e:
            # LLM failed or returned invalid JSON
            import logging
            logging.getLogger(__name__).warning(f"LLM generation failed, falling back: {e}")
            return None

    def _generate_deterministic_fallback(
        self, target_date: str, metrics: dict, evidence: dict, user_language: str = "en"
    ) -> AdaptiveSuggestionsPayload:
        """
        Generate suggestions using deterministic rules.
        
        Rules:
        - interruptions_count > 5 → unexpected_meetings → schedule_buffer with action spec
        - completion_rate < 0.5 and late_tasks > 3 → capacity_mismatch → reduce_scope (no action spec)
        - afternoon_completion_rate < morning_completion_rate by >30% → low_energy_afternoon → increase_energy (no action spec)
        """
        comp_rate = metrics.get("completion_rate", 0)
        late_count = metrics.get("late_tasks", 0)
        int_count = metrics.get("interruptions_count", 0)
        m_comp = metrics.get("morning_completion_rate", 0)
        a_comp = metrics.get("afternoon_completion_rate", 0)
        workload_ratio = metrics.get("workload_ratio", 0)

        primary = BottleneckType.OVERESTIMATION
        candidates = []

        # Localized summaries
        if user_language == "ru":
            summary_default = "Стандартное выполнение без значительных узких мест."
            summary_meetings = "План был нарушен из-за чрезмерных прерываний и незапланированных встреч."
            summary_capacity = "План оказался больше, чем день мог реально поддержать, несколько задач завершились поздно."
            summary_energy = "Качество выполнения значительно снизилось во второй половине дня по сравнению с утром."

            change_buffer = "Запланировать 1-часовой буферный блок для обработки неожиданных прерываний."
            reason_buffer = "Наблюдалось большое количество прерываний."
            buffer_title = "Буферный блок для прерываний"
            buffer_description = "Зарезервированное время для обработки неожиданных задач и прерываний"

            change_reduce = "Сократить завтрашний объем, сосредоточившись только на 3 приоритетных задачах."
            reason_reduce = "Текущая нагрузка превысила доступные возможности, что привело к опозданию задач."

            change_energy = "Запланировать восстановительный перерыв или прогулку сразу после обеда."
            reason_energy = "Показатели завершения во второй половине дня значительно ниже утренних."
        else:
            summary_default = "Standard execution without major detected bottlenecks."
            summary_meetings = "The plan was disrupted by excessive interruptions and unexpected meetings."
            summary_capacity = "The plan appears larger than the day could realistically support, with multiple tasks finishing late."
            summary_energy = "Execution quality degraded significantly in the afternoon compared to the morning."

            change_buffer = "Schedule a 1-hour buffer block to handle unexpected interruptions."
            reason_buffer = "High number of interruptions observed."
            buffer_title = "Buffer block for interruptions"
            buffer_description = "Reserved time to handle unexpected tasks and interruptions"

            change_reduce = "Reduce tomorrow's scope by focusing on only the top 3 priority tasks."
            reason_reduce = "Current workload exceeded available capacity, leading to late tasks."

            change_energy = "Schedule a recovery break or walk right after lunch."
            reason_energy = "Afternoon completion rates are significantly lower than morning rates."

        summary = summary_default

        # Apply rules in priority order
        if workload_ratio > 1.2:
            primary = BottleneckType.OVERESTIMATION
            summary = summary_capacity

            candidates.append({
                "candidate_kind": CandidateKind.REDUCE_SCOPE.value,
                "target_ref": None,
                "proposed_change": change_reduce,
                "reason_summary": reason_reduce,
                "action_spec": None,
                "acceptance_required": True,
            })
        elif int_count > 5:
            primary = BottleneckType.UNEXPECTED_MEETINGS
            summary = summary_meetings

            # Generate structured action spec for schedule_buffer
            next_day = datetime.strptime(target_date, "%Y-%m-%d") + timedelta(days=1)
            buffer_start = next_day.replace(hour=14, minute=0, second=0, microsecond=0)
            buffer_end = buffer_start + timedelta(hours=1)

            action_spec = {
                "action_type": AdaptationActionType.CREATE_CALENDAR_SLOT.value,
                "payload": {
                    "title": buffer_title,
                    "description": buffer_description,
                    "start_time": buffer_start.isoformat(),
                    "end_time": buffer_end.isoformat(),
                    "location": None,
                    "all_day": False,
                }
            }

            candidates.append({
                "candidate_kind": CandidateKind.SCHEDULE_BUFFER.value,
                "target_ref": None,
                "proposed_change": change_buffer,
                "reason_summary": reason_buffer,
                "action_spec": action_spec,
                "acceptance_required": True,
            })
        elif comp_rate < 0.5 and late_count > 3:
            primary = BottleneckType.CAPACITY_MISMATCH
            summary = summary_capacity
            candidates.append({
                "candidate_kind": CandidateKind.REDUCE_SCOPE.value,
                "target_ref": None,
                "proposed_change": change_reduce,
                "reason_summary": reason_reduce,
                "action_spec": None,
                "acceptance_required": True,
            })
        elif (m_comp - a_comp) > 0.3:
            primary = BottleneckType.LOW_ENERGY_AFTERNOON
            summary = summary_energy
            candidates.append({
                "candidate_kind": CandidateKind.INCREASE_ENERGY.value,
                "target_ref": None,
                "proposed_change": change_energy,
                "reason_summary": reason_energy,
                "action_spec": None,
                "acceptance_required": True,
            })

        # Generate task-to-calendar suggestions for high-scored tasks.
        # These are scheduled on the next day using a deterministic fallback,
        # so today's remaining calendar capacity should not block generation.
        high_scored_tasks = evidence.get("high_scored_pending_tasks", [])

        if high_scored_tasks:
            # Localized templates
            if user_language == "ru":
                change_template = "Зарезервировать время в календаре для задачи '{task_title}'"
                reason_template = "Задача '{task_title}' имеет высокий приоритет (оценка {score}) и нуждается в гарантированном времени для выполнения"
                slot_description_template = "Зарезервированное время для задачи '{task_title}'"
            else:
                change_template = "Reserve calendar time for task '{task_title}'"
                reason_template = "Task '{task_title}' has high priority (score {score}) and needs guaranteed time for completion"
                slot_description_template = "Reserved time for task '{task_title}'"

            # Generate suggestions for top 3 high-scored tasks with duration
            next_day = datetime.strptime(target_date, "%Y-%m-%d") + timedelta(days=1)
            slot_start_hour = 9  # Start suggesting from 9 AM

            task_count = 0
            for task_data in high_scored_tasks[:3]:
                # Use default duration if not provided
                duration_minutes = task_data.get("estimated_duration_minutes")
                if duration_minutes is None:
                    duration_minutes = 60  # Default duration in minutes
                elif duration_minutes <= 0 or duration_minutes > 240:
                    continue  # Skip invalid durations

                # Calculate slot times
                slot_start = next_day.replace(hour=slot_start_hour, minute=0, second=0, microsecond=0)
                slot_end = slot_start + timedelta(minutes=duration_minutes)

                # Move to next available slot for next task
                slot_start_hour = slot_end.hour + (1 if slot_end.minute > 0 else 0)
                if slot_start_hour >= 18:  # Don't suggest past 6 PM
                    break

                action_spec = {
                    "action_type": AdaptationActionType.CREATE_CALENDAR_SLOT.value,
                    "payload": {
                        "title": task_data["title"],
                        "description": slot_description_template.format(task_title=task_data["title"]),
                        "start_time": slot_start.isoformat(),
                        "end_time": slot_end.isoformat(),
                        "location": None,
                        "all_day": False,
                    }
                }

                candidates.append({
                    "candidate_kind": CandidateKind.TASK_TO_CALENDAR.value,
                    "target_ref": task_data["id"],
                    "proposed_change": change_template.format(task_title=task_data["title"]),
                    "reason_summary": reason_template.format(
                        task_title=task_data["title"],
                        score=task_data["scheduling_score"]
                    ),
                    "action_spec": action_spec,
                    "acceptance_required": True,
                })

                task_count += 1
                if task_count >= 3:  # Limit to 3 task-to-calendar suggestions
                    break

        explanation = ExecutionExplanation(
            summary_text=summary,
            primary_bottleneck=primary,
            contributing_factors=[],
            evidence_refs=["metric:completion_rate", "metric:late_tasks"],
        )

        return AdaptiveSuggestionsPayload(
            execution_explanation=explanation,
            adaptation_candidates=candidates,
            task_candidates=[],
        )

    async def _persist_suggestions(
        self, review_id: str, target_date: str, payload: AdaptiveSuggestionsPayload, orchestration_run_id: Optional[str] = None
    ):
        """Persist DailyReview, AdaptationCandidates, and TaskCandidates atomically."""
        # Begin transaction - we'll use the repository connection directly
        conn = self.suggestions_repo.connection

        try:
            # Begin transaction
            await conn.execute("BEGIN")

            # 1. Create or update DailyReview
            review = DailyReview(
                id=review_id,
                date=target_date,
                summary_text=payload.execution_explanation.summary_text,
                primary_bottleneck=payload.execution_explanation.primary_bottleneck,
                contributing_factors=payload.execution_explanation.contributing_factors,
                evidence_refs=payload.execution_explanation.evidence_refs,
                last_suggestions_generated_at=datetime.now(),
                orchestration_run_id=orchestration_run_id,
            )

            # Check if review already exists
            existing = await self.suggestions_repo.get_daily_review_by_date(target_date)
            if existing:
                # Update existing review with new generation timestamp
                review.id = existing.id
                review.created_at = existing.created_at
                await self.suggestions_repo.update_daily_review(review, commit=False)

                # Clear old pending candidates before adding new ones
                await self.suggestions_repo.delete_pending_candidates_for_review(existing.id, commit=False)
            else:
                await self.suggestions_repo.create_daily_review(review, commit=False)

            # 2. Create AdaptationCandidates
            for c in payload.adaptation_candidates:
                action_spec = None
                if c.get("action_spec"):
                    action_spec = AdaptationActionSpec.model_validate(c["action_spec"])

                ac = AdaptationCandidate(
                    id=str(uuid.uuid4()),
                    review_id=review.id,
                    candidate_kind=CandidateKind(c["candidate_kind"]),
                    target_ref=c.get("target_ref"),
                    proposed_change=c["proposed_change"],
                    reason_summary=c["reason_summary"],
                    action_spec=action_spec,
                )
                await self.suggestions_repo.create_adaptation_candidate(ac, commit=False)

            # 3. Create TaskCandidates
            # Phase 1 contract: persist exactly the generation-time deduped payload.
            # Do not apply a broader title-based suppression here, or we risk silently
            # suppressing against completed/old tasks outside the intended same-day active corpus.
            for tc in payload.task_candidates:
                tk = TaskCandidate(
                    id=str(uuid.uuid4()),
                    review_id=review.id,
                    text=tc["text"],
                    priority=TaskPriority(tc["priority"]),
                    reason_summary=tc["reason_summary"],
                    estimated_duration_minutes=tc.get("estimated_duration_minutes"),
                    tags=tc.get("tags"),
                )
                await self.suggestions_repo.create_task_candidate(tk, commit=False)

            # Commit transaction
            await conn.commit()

        except Exception:
            # Rollback on any exception
            await conn.rollback()
            raise
