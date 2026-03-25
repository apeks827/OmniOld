"""Adaptation candidate materialization service for adaptive suggestions."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from typing import Optional

from opti.core.errors import ConflictError, NotFoundError
from opti.core.llm_service import LLMService
from opti.domains.calendar.service import CalendarService
from opti.domains.suggestions.models import (
    AdaptationActionType,
    AppliedAdaptationResult,
    CandidateKind,
    MaterializedAdaptationCandidateResult,
    SuggestionStatus,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.models import TaskPriority
from opti.domains.tasks.service import TaskService

logger = logging.getLogger(__name__)


class AdaptationCandidateService:
    """Explicit acceptance/materialization flow for adaptation candidates."""

    def __init__(
        self,
        suggestions_repository: SuggestionsRepository,
        calendar_service: CalendarService,
        task_service: TaskService,
        llm_service: Optional[LLMService] = None,
    ) -> None:
        self.suggestions_repository = suggestions_repository
        self.calendar_service = calendar_service
        self.task_service = task_service
        self.llm_service = llm_service or LLMService()

    async def _generate_reduce_scope_subtasks(self, candidate) -> list[dict[str, str]]:
        """Generate 2-3 focused subtasks for a reduce_scope adaptation candidate."""
        target_context = ""
        original_task = None

        if candidate.target_ref:
            try:
                original_task = await self.task_service.get_task(candidate.target_ref)
                target_context = (
                    f"task_id={original_task.id}\n"
                    f"title={original_task.title}\n"
                    f"description={original_task.description or ''}\n"
                    f"priority={original_task.priority.value}\n"
                    f"status={original_task.status.value}\n"
                    f"due_date={original_task.due_date.isoformat() if original_task.due_date else ''}\n"
                    f"estimated_duration_minutes={original_task.estimated_duration_minutes if original_task.estimated_duration_minutes is not None else ''}"
                )
            except Exception as exc:
                logger.warning(
                    "Failed to load target task for reduce_scope materialization",
                    extra={"candidate_id": candidate.id, "target_ref": candidate.target_ref, "error": str(exc)},
                )

        sys_prompt = (
            "You are a planning assistant that decomposes one overloaded task into 2 or 3 smaller, concrete subtasks. "
            "Return JSON only with shape: {\"subtasks\": [{\"title\": string, \"description\": string|null, \"estimated_duration_minutes\": integer|null}, ...]}. "
            "Rules: produce 2 or 3 subtasks only; titles must be actionable and concise; descriptions optional; "
            "duration in minutes (15-240 typical), optional if uncertain; "
            "preserve the input language; do not include markdown or explanations."
        )
        usr_prompt = (
            f"candidate_kind=reduce_scope\n"
            f"proposed_change={candidate.proposed_change}\n"
            f"reason_summary={candidate.reason_summary}\n"
            f"target_ref={candidate.target_ref or ''}\n"
            f"task_context:\n{target_context or '(no linked task context available)'}\n\n"
            "Decompose this into 2-3 smaller subtasks as valid JSON."
        )

        response_text = await self.llm_service.generate_suggestions_raw(sys_prompt, usr_prompt)
        if not response_text:
            raise ConflictError(
                "Reduce-scope adaptation could not be materialized because task decomposition is unavailable",
                {"candidate_id": candidate.id, "candidate_kind": candidate.candidate_kind.value},
            )

        try:
            payload = json.loads(response_text)
        except json.JSONDecodeError as exc:
            raise ConflictError(
                "Reduce-scope adaptation returned invalid decomposition JSON",
                {"candidate_id": candidate.id, "error": str(exc)},
            ) from exc

        subtasks = payload.get("subtasks") if isinstance(payload, dict) else None
        if not isinstance(subtasks, list) or not (2 <= len(subtasks) <= 3):
            raise ConflictError(
                "Reduce-scope adaptation must produce 2-3 subtasks",
                {"candidate_id": candidate.id},
            )

        normalized_subtasks: list[dict[str, str]] = []
        for item in subtasks:
            if not isinstance(item, dict):
                raise ConflictError(
                    "Reduce-scope adaptation returned malformed subtasks",
                    {"candidate_id": candidate.id},
                )
            title = str(item.get("title") or "").strip()
            description = item.get("description")
            duration = item.get("estimated_duration_minutes")
            
            if not title:
                raise ConflictError(
                    "Reduce-scope adaptation returned a subtask without title",
                    {"candidate_id": candidate.id},
                )
            
            if duration is not None and not isinstance(duration, int):
                raise ConflictError(
                    "Reduce-scope adaptation returned invalid duration type",
                    {"candidate_id": candidate.id},
                )
            
            normalized_subtasks.append(
                {
                    "title": title,
                    "description": str(description).strip() if description else None,
                    "estimated_duration_minutes": duration if isinstance(duration, int) else None,
                }
            )

        return normalized_subtasks

    async def _create_reduce_scope_materialization(self, candidate) -> AppliedAdaptationResult:
        """Create real subtasks for a reduce_scope adaptation candidate."""
        subtasks = await self._generate_reduce_scope_subtasks(candidate)

        source_task = None
        if candidate.target_ref:
            try:
                source_task = await self.task_service.get_task(candidate.target_ref)
            except Exception:
                source_task = None

        created_tasks = []
        inherited_priority = source_task.priority if source_task else TaskPriority.MEDIUM
        inherited_due_date = source_task.due_date if source_task else None

        for subtask in subtasks:
            created_task = await self.task_service.create_task(
                title=subtask["title"],
                description=subtask.get("description"),
                priority=inherited_priority,
                due_date=inherited_due_date,
                estimated_duration_minutes=subtask.get("estimated_duration_minutes"),
                commit=False,
            )
            created_tasks.append(created_task)

        primary_task = created_tasks[0]
        return AppliedAdaptationResult(
            entity_type="task_bundle",
            entity_id=primary_task.id,
            payload={
                "source_task_id": source_task.id if source_task else candidate.target_ref,
                "subtasks": [
                    {
                        "id": task.id,
                        "title": task.title,
                        "description": task.description,
                        "priority": task.priority.value,
                        "status": task.status.value,
                        "due_date": task.due_date.isoformat() if task.due_date else None,
                    }
                    for task in created_tasks
                ],
                "subtask_ids": [task.id for task in created_tasks],
                "decomposition_count": len(created_tasks),
            },
        )

    async def _legacy_schedule_buffer_payload(self, candidate) -> dict[str, object]:
        """Build a deterministic fallback payload for legacy schedule_buffer rows without action_spec."""
        review = await self.suggestions_repository.get_daily_review_by_id(candidate.review_id)
        base_date = datetime.strptime(review.date, "%Y-%m-%d") if review else datetime.now()
        next_day = base_date + timedelta(days=1)
        buffer_start = next_day.replace(hour=14, minute=0, second=0, microsecond=0)
        buffer_end = buffer_start + timedelta(hours=1)

        is_non_ascii = any(ord(ch) > 127 for ch in candidate.proposed_change)
        title = "Буферный блок" if is_non_ascii else "Buffer block"
        description = (
            "Зарезервированное время для обработки неожиданных задач и прерываний"
            if is_non_ascii
            else "Reserved time to handle unexpected tasks and interruptions"
        )

        return {
            "title": title,
            "description": description,
            "start_time": buffer_start.isoformat(),
            "end_time": buffer_end.isoformat(),
            "location": None,
            "all_day": False,
        }

    async def _create_schedule_buffer_materialization(self, candidate) -> AppliedAdaptationResult:
        """Create a calendar slot for a schedule_buffer adaptation candidate."""
        if candidate.action_spec is None:
            if candidate.candidate_kind != CandidateKind.SCHEDULE_BUFFER:
                raise ConflictError(
                    "Adaptation candidate cannot be materialized because it has no structured action spec",
                    {"candidate_id": candidate.id, "candidate_kind": candidate.candidate_kind.value},
                )
            payload = await self._legacy_schedule_buffer_payload(candidate)
        else:
            if candidate.action_spec.action_type != AdaptationActionType.CREATE_CALENDAR_SLOT:
                raise ConflictError(
                    "Unsupported adaptation action type",
                    {
                        "candidate_id": candidate.id,
                        "candidate_kind": candidate.candidate_kind.value,
                        "action_type": candidate.action_spec.action_type.value,
                    },
                )
            payload = candidate.action_spec.payload

        try:
            start_time = datetime.fromisoformat(payload["start_time"])
            end_time = datetime.fromisoformat(payload["end_time"])
            title = payload["title"]
            description = payload.get("description")
            location = payload.get("location")
            all_day = bool(payload.get("all_day", False))
        except (KeyError, TypeError, ValueError) as exc:
            raise ConflictError(
                "Adaptation candidate has invalid structured action spec",
                {"candidate_id": candidate.id, "error": str(exc)},
            ) from exc

        slot = await self.calendar_service.create_slot(
            title=title,
            description=description,
            start_time=start_time,
            end_time=end_time,
            location=location,
            all_day=all_day,
            commit=False,
        )

        return AppliedAdaptationResult(
            entity_type="calendar_slot",
            entity_id=slot.id,
            payload={
                "id": slot.id,
                "title": slot.title,
                "description": slot.description,
                "start_time": slot.start_time.isoformat(),
                "end_time": slot.end_time.isoformat(),
                "location": slot.location,
                "all_day": slot.all_day,
            },
        )

    async def accept_and_materialize(self, candidate_id: str) -> MaterializedAdaptationCandidateResult:
        """
        Accept an adaptation candidate and deterministically materialize it.

        Behavior:
        - missing candidate -> NotFoundError
        - dismissed candidate -> ConflictError
        - accepted + applied candidate -> return existing result idempotently
        - reduce_scope candidate -> LLM-driven task decomposition
        - schedule_buffer candidate -> deterministic calendar slot creation
        - unsupported/no structured action spec -> ConflictError
        """
        candidate = await self.suggestions_repository.get_adaptation_candidate_by_id(candidate_id)
        if candidate is None:
            raise NotFoundError("Adaptation candidate not found", {"candidate_id": candidate_id})

        if candidate.status == SuggestionStatus.DISMISSED:
            raise ConflictError(
                "Dismissed adaptation candidate cannot be accepted",
                {"candidate_id": candidate_id},
            )

        if candidate.applied_entity_type and candidate.applied_entity_id and candidate.applied_result:
            if candidate.status != SuggestionStatus.ACCEPTED:
                await self.suggestions_repository.update_adaptation_candidate_materialization(
                    candidate_id=candidate.id,
                    status=SuggestionStatus.ACCEPTED,
                    applied_entity_type=candidate.applied_entity_type,
                    applied_entity_id=candidate.applied_entity_id,
                    applied_result=candidate.applied_result,
                    applied_at=candidate.applied_at or datetime.now(),
                )
                candidate = await self.suggestions_repository.get_adaptation_candidate_by_id(candidate.id)

            return MaterializedAdaptationCandidateResult(
                candidate=candidate,
                applied_entity_type=candidate.applied_entity_type,
                applied_entity_id=candidate.applied_entity_id,
                applied_result=candidate.applied_result.payload,
                mutation_applied=False,
            )

        connection = self.suggestions_repository.connection

        try:
            await connection.execute("BEGIN")

            if candidate.candidate_kind == CandidateKind.REDUCE_SCOPE:
                applied_result = await self._create_reduce_scope_materialization(candidate)
            else:
                applied_result = await self._create_schedule_buffer_materialization(candidate)

            applied_at = datetime.now()

            await self.suggestions_repository.update_adaptation_candidate_materialization(
                candidate_id=candidate.id,
                status=SuggestionStatus.ACCEPTED,
                applied_entity_type=applied_result.entity_type,
                applied_entity_id=applied_result.entity_id,
                applied_result=applied_result,
                applied_at=applied_at,
                commit=False,
            )

            await connection.commit()
        except Exception:
            await connection.rollback()
            raise

        candidate = await self.suggestions_repository.get_adaptation_candidate_by_id(candidate.id)

        return MaterializedAdaptationCandidateResult(
            candidate=candidate,
            applied_entity_type=applied_result.entity_type,
            applied_entity_id=applied_result.entity_id,
            applied_result=applied_result.payload,
            mutation_applied=True,
        )
