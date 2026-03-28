"""Task candidate materialization service for adaptive suggestions."""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta
from typing import List, Optional, Set

from opti.core.errors import NotFoundError
from opti.domains.suggestions.day_aware_acceptance_service import DayAwareAcceptanceService
from opti.domains.suggestions.enrichment import TaskEnrichmentService
from opti.domains.suggestions.models import (
    DuplicateWarning,
    MaterializationOption,
    MaterializedTaskCandidateResult,
    SimilarTaskInfo,
    SuggestionStatus,
)
from opti.domains.tasks.repository import TaskRepository as DomainTaskRepository

_BATCH_TAG_PREFIX = "batch"
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.suggestions.placement import PlacementService
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.models import TaskPriority as DomainTaskPriority
from opti.domains.tasks.service import TaskService

logger = logging.getLogger(__name__)


_PRIORITY_MAP = {
    "low": DomainTaskPriority.LOW,
    "medium": DomainTaskPriority.MEDIUM,
    "high": DomainTaskPriority.HIGH,
}


class TaskCandidateService:
    """Explicit acceptance/materialization flow for task candidates."""

    def __init__(
        self,
        suggestions_repository: SuggestionsRepository,
        task_service: TaskService,
        enrichment_service: TaskEnrichmentService,
        placement_service: Optional[PlacementService] = None,
        calendar_repository: Optional[CalendarRepository] = None,
    ) -> None:
        self.suggestions_repository = suggestions_repository
        self.task_service = task_service
        self.enrichment_service = enrichment_service
        self.placement_service = placement_service or PlacementService()
        self.calendar_repository = calendar_repository or CalendarRepository(suggestions_repository.connection)

    async def accept_and_materialize(
        self,
        candidate_id: str,
        materialization_option: Optional[MaterializationOption] = None,
        attach_to_task_id: Optional[str] = None,
    ) -> MaterializedTaskCandidateResult:
        """
        Accept a task candidate and deterministically materialize it into a real task.

        Behavior:
        - missing candidate -> NotFoundError
        - pending candidate -> create one task, store linkage, mark accepted
        - accepted + linked candidate -> return existing materialization idempotently
        - dismissed candidate -> do not materialize; keep explicit lifecycle semantics
        
        All database operations are wrapped in atomic transactions to prevent partial failures.
        """
        candidate = await self.suggestions_repository.get_task_candidate_by_id(candidate_id)
        if candidate is None:
            raise NotFoundError("Task candidate not found", {"candidate_id": candidate_id})

        if candidate.status == SuggestionStatus.DISMISSED:
            raise ValueError("Dismissed task candidate cannot be accepted")

        if candidate.materialized_task_id:
            task = await self.task_service.get_task(candidate.materialized_task_id)
            if candidate.status != SuggestionStatus.ACCEPTED:
                # Update candidate status to accepted and return existing task
                await self.suggestions_repository.update_task_candidate_materialization(
                    candidate_id=candidate.id,
                    status=SuggestionStatus.ACCEPTED,
                    materialized_task_id=task.id,
                )
                candidate = await self.suggestions_repository.get_task_candidate_by_id(candidate.id)
            return MaterializedTaskCandidateResult(
                candidate=candidate,
                task_id=task.id,
                task_created=False,
            )

        if candidate.status == SuggestionStatus.ACCEPTED:
            # Accepted without linkage should still converge to a materialized task.
            # This preserves Stage 2 data where status may already be flipped.
            pass

        # Get the connection to use for transaction
        connection = self.suggestions_repository.connection

        try:
            await connection.execute("BEGIN")

            # Stage 11 keeps enrichment persistence and task materialization in one transaction
            # so accept never leaves behind a half-materialized candidate with cached metadata only.
            estimated_duration_minutes = candidate.estimated_duration_minutes
            if estimated_duration_minutes is None:
                estimated_duration_minutes = await self.enrichment_service.estimate_duration(
                    title=candidate.text,
                    description=candidate.reason_summary,
                    priority=candidate.priority,
                    reason_summary=candidate.reason_summary,
                )
                # Persist estimated duration back to candidate within the same transaction
                await self.suggestions_repository.update_task_candidate_duration(
                    candidate.id, estimated_duration_minutes, commit=False
                )

            # Preserve any precomputed enrichment on accept so review-time/manual values win
            # over a fresh LLM pass at materialization time.
            tags = candidate.tags
            if tags is None:
                tags = await self.enrichment_service.extract_tags(candidate.text)
                # Persist extracted tags back to candidate within the same transaction
                await self.suggestions_repository.update_task_candidate_tags(
                    candidate.id, tags, commit=False
                )

            # Soft duplicate guard only: warn on exact-title match but do not auto-reuse.
            # Real dedup/materialization policy is deferred to Stage 12.
            existing_task = await self.suggestions_repository.find_task_by_title(candidate.text)
            if existing_task:
                logger.warning(
                    "Task candidate exact-title collision detected; proceeding with new materialization "
                    "because Stage 11 duplicate guard is advisory only. candidate_id=%s existing_task_id=%s title=%r",
                    candidate.id,
                    existing_task.id,
                    candidate.text,
                )

            # Create the task and link it to the candidate in the same transaction
            task = await self.task_service.create_task(
                title=candidate.text,
                description=candidate.reason_summary,
                priority=_PRIORITY_MAP[candidate.priority.value],
                estimated_duration_minutes=estimated_duration_minutes,
                tags=tags,
                commit=False,  # Don't commit yet, we'll commit at the end of our transaction
            )

            # Update candidate with materialization info in the same transaction
            await self.suggestions_repository.update_task_candidate_materialization(
                candidate_id=candidate.id,
                status=SuggestionStatus.ACCEPTED,
                materialized_task_id=task.id,
                commit=False,
            )

            await connection.commit()
            candidate = await self.suggestions_repository.get_task_candidate_by_id(candidate.id)

            # Stage 12 Phase 2: Accept-time duplicate advisory (informational post-create warning)
            duplicate_warning = await self._check_accept_time_duplicates(task.id, task.title)

            # Stage 12 Phase 3: Accept-time placement recommendation (deterministic, post-create)
            placement_json = await self._compute_placement_recommendation(
                candidate=candidate,
                task_title=task.title,
                estimated_duration_minutes=estimated_duration_minutes,
                tags=tags,
            )
            if placement_json is not None:
                try:
                    await self.suggestions_repository.update_task_candidate_placement(
                        candidate.id,
                        placement_json,
                        commit=True,
                    )
                    candidate = await self.suggestions_repository.get_task_candidate_by_id(candidate.id)
                except Exception as e:
                    logger.warning(
                        "Placement persistence failed after task materialization: candidate_id=%s task_id=%s error=%s",
                        candidate.id,
                        task.id,
                        e,
                    )

            # Stage 13 Phase 3: Day-aware acceptance recommendation (post-create, fail-open)
            recommended_option, attachment_opportunities, day_context_warning = await self._compute_day_aware_acceptance(
                candidate_id=candidate.id,
                candidate_text=candidate.text,
                candidate_duration_minutes=estimated_duration_minutes,
                candidate_tags=tags,
            )

            # Handle attach_to_task materialization if requested
            if materialization_option == MaterializationOption.ATTACH_TO_TASK and attach_to_task_id:
                await self._apply_attachment_materialization(
                    task_id=task.id,
                    attach_to_task_id=attach_to_task_id,
                    tags=tags,
                )

            return MaterializedTaskCandidateResult(
                candidate=candidate,
                task_id=task.id,
                task_created=True,
                duplicate_warning=duplicate_warning,
                recommended_option=recommended_option,
                materialization_option=materialization_option or MaterializationOption.CREATE_TODAY,
                attachment_opportunities=attachment_opportunities,
                day_context_warning=day_context_warning,
            )
        except Exception:
            await connection.rollback()
            raise

    async def _compute_day_aware_acceptance(
        self,
        candidate_id: str,
        candidate_text: str,
        candidate_duration_minutes: Optional[int],
        candidate_tags: Optional[List[str]],
    ):
        """Compute Stage 13 Phase 3 day-aware acceptance recommendation."""
        try:
            task_repo = DomainTaskRepository(self.suggestions_repository.connection)
            all_tasks = await task_repo.list_tasks(limit=200)
            pending_tasks = [
                task for task in all_tasks
                if task.status.value in ("pending", "in_progress")
            ]

            current_time = datetime.now()
            target_date = current_time.date()
            day_start = datetime.combine(target_date, datetime.min.time()).replace(hour=0, minute=0)
            day_end = day_start + timedelta(days=1)
            calendar_slots = await self.calendar_repository.list_slots(
                start_date=day_start,
                end_date=day_end,
                limit=200,
            )

            service = DayAwareAcceptanceService()
            return await service.compute_acceptance_recommendation(
                candidate_id=candidate_id,
                candidate_text=candidate_text,
                candidate_duration_minutes=candidate_duration_minutes,
                candidate_tags=candidate_tags,
                target_date=target_date,
                current_time=current_time,
                pending_tasks=pending_tasks,
                calendar_slots=calendar_slots,
            )
        except Exception as e:
            logger.warning(
                "Day-aware acceptance computation failed: candidate_id=%s error=%s",
                candidate_id,
                e,
                exc_info=True,
            )
            return MaterializationOption.CREATE_TODAY, [], None

    async def _apply_attachment_materialization(
        self,
        task_id: str,
        attach_to_task_id: str,
        tags: Optional[List[str]],
    ) -> None:
        """Stage 13 MVP attach materialization: independent task + shared batch tag only."""
        try:
            target_task = await self.task_service.get_task(attach_to_task_id)
        except Exception as e:
            logger.warning(
                "attach_to_task target lookup failed: attach_to_task_id=%s error=%s",
                attach_to_task_id,
                e,
            )
            return

        today_str = datetime.now().date().isoformat()
        batch_type = "attachment"
        batch_tag = f"{_BATCH_TAG_PREFIX}-{batch_type}-{today_str}"

        source_tags = tags or []
        target_tags = target_task.tags or []
        merged_tags = []
        for tag in [*source_tags, *target_tags, batch_tag]:
            if tag and tag not in merged_tags:
                merged_tags.append(tag)

        try:
            task_repo = DomainTaskRepository(self.suggestions_repository.connection)
            await task_repo.update_task(task_id, tags=merged_tags)
            await task_repo.update_task(attach_to_task_id, tags=merged_tags)
        except Exception as e:
            logger.warning(
                "attach_to_task shared-tag materialization failed: task_id=%s attach_to_task_id=%s error=%s",
                task_id,
                attach_to_task_id,
                e,
                exc_info=True,
            )

    async def _check_accept_time_duplicates(
        self,
        task_id: str,
        task_title: str
    ) -> Optional[DuplicateWarning]:
        """
        Check for similar existing tasks after task creation (Stage 12 Phase 2).
        
        Comparison corpus: existing tasks with status IN ('pending', 'in_progress')
        created within last 7 days, max 50 tasks.
        
        Detection rules (deterministic only):
        1. Exact title match (case-insensitive, normalized)
        2. Token-overlap similarity > 80%
        
        Returns:
            DuplicateWarning if similar tasks found, None otherwise
        """
        try:
            # Fetch comparison corpus: pending/in_progress tasks from last 7 days, max 50
            cutoff_date = datetime.now() - timedelta(days=7)
            connection = self.suggestions_repository.connection

            query = """
                SELECT id, title, created_at
                FROM tasks
                WHERE id != ?
                  AND status IN ('pending', 'in_progress')
                  AND created_at >= ?
                ORDER BY created_at DESC
                LIMIT 50
            """

            cursor = await connection.execute(query, (task_id, cutoff_date.isoformat()))
            rows = await cursor.fetchall()

            if not rows:
                return None

            # Normalize new task title
            normalized_title = self._normalize_text(task_title)
            title_tokens = self._tokenize(normalized_title)

            similar_tasks: List[SimilarTaskInfo] = []

            for row in rows:
                existing_id = row[0]
                existing_title = row[1]
                existing_created_at = datetime.fromisoformat(row[2])

                # Rule 1: Exact match (case-insensitive, normalized)
                normalized_existing = self._normalize_text(existing_title)
                if normalized_title == normalized_existing:
                    similar_tasks.append(SimilarTaskInfo(
                        id=existing_id,
                        title=existing_title,
                        created_at=existing_created_at,
                        similarity_score=1.0
                    ))
                    logger.info(
                        "Accept-time duplicate advisory: exact match detected. new_task_id=%s existing_task_id=%s title=%r",
                        task_id,
                        existing_id,
                        task_title
                    )
                    continue

                # Rule 2: Token-overlap similarity > 80%
                existing_tokens = self._tokenize(normalized_existing)
                overlap = self._calculate_token_overlap(title_tokens, existing_tokens)

                if overlap > 0.8:
                    similar_tasks.append(SimilarTaskInfo(
                        id=existing_id,
                        title=existing_title,
                        created_at=existing_created_at,
                        similarity_score=overlap
                    ))
                    logger.info(
                        "Accept-time duplicate advisory: high token overlap detected. new_task_id=%s existing_task_id=%s similarity=%.2f title=%r",
                        task_id,
                        existing_id,
                        overlap,
                        task_title
                    )

            if similar_tasks:
                return DuplicateWarning(
                    detected=True,
                    similar_tasks=similar_tasks
                )

            return None

        except Exception as e:
            logger.warning("Accept-time duplicate check failed: %s (fail-open)", e)
            return None

    async def _compute_placement_recommendation(
        self,
        candidate,
        task_title: str,
        estimated_duration_minutes: Optional[int],
        tags: Optional[List[str]],
    ) -> Optional[dict]:
        """
        Compute placement recommendation for accepted task (Stage 12 Phase 3).
        
        Returns placement_json dict or None if placement cannot be computed.
        Fail-open: errors are logged but do not block task acceptance.
        """
        if estimated_duration_minutes is None or estimated_duration_minutes <= 0:
            logger.debug(
                "Placement skipped: no valid duration. candidate_id=%s task_title=%r",
                candidate.id,
                task_title,
            )
            return None

        try:
            # Determine target date (default: today)
            current_time = datetime.now()
            target_date = current_time.date()

            # Fetch calendar slots for target date
            calendar_slots = await self.calendar_repository.list_slots(
                start_date=datetime.combine(target_date, datetime.min.time()),
                end_date=datetime.combine(target_date, datetime.max.time()),
            )

            # Compute placement recommendation
            placement_json = await self.placement_service.recommend_placement(
                task_title=task_title,
                estimated_duration_minutes=estimated_duration_minutes,
                tags=tags,
                target_date=target_date,
                calendar_slots=calendar_slots,
                current_time=current_time,
            )

            if placement_json:
                logger.info(
                    "Placement recommendation computed: candidate_id=%s task_title=%r recommended_start=%s confidence=%s",
                    candidate.id,
                    task_title,
                    placement_json.get("recommended_start_time"),
                    placement_json.get("confidence"),
                )

            return placement_json

        except Exception as e:
            logger.warning(
                "Placement computation failed: candidate_id=%s task_title=%r error=%s (fail-open)",
                candidate.id,
                task_title,
                e,
                exc_info=True,
            )
            return None

    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison (matches deduplication_service logic)."""
        text = text.lower()
        text = re.sub(r'[^\w\s]', '', text)
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        return text

    def _tokenize(self, text: str) -> Set[str]:
        """Tokenize normalized text into words."""
        return set(text.split())

    def _calculate_token_overlap(self, tokens1: Set[str], tokens2: Set[str]) -> float:
        """Calculate Jaccard similarity between two token sets."""
        if not tokens1 or not tokens2:
            return 0.0

        intersection = tokens1 & tokens2
        union = tokens1 | tokens2

        return len(intersection) / len(union) if union else 0.0
