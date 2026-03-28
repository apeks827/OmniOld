"""Task candidate materialization service for adaptive suggestions."""

from __future__ import annotations

import logging

from opti.core.errors import NotFoundError
from opti.domains.suggestions.enrichment import TaskEnrichmentService
from opti.domains.suggestions.models import (
    MaterializedTaskCandidateResult,
    SuggestionStatus,
)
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
    ) -> None:
        self.suggestions_repository = suggestions_repository
        self.task_service = task_service
        self.enrichment_service = enrichment_service

    async def accept_and_materialize(self, candidate_id: str) -> MaterializedTaskCandidateResult:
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

            return MaterializedTaskCandidateResult(
                candidate=candidate,
                task_id=task.id,
                task_created=True,
            )
        except Exception:
            await connection.rollback()
            raise
