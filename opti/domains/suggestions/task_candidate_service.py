"""Task candidate materialization service for adaptive suggestions."""

from __future__ import annotations

from opti.core.errors import NotFoundError
from opti.domains.suggestions.models import (
    MaterializedTaskCandidateResult,
    SuggestionStatus,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.models import TaskPriority as DomainTaskPriority
from opti.domains.tasks.service import TaskService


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
    ) -> None:
        self.suggestions_repository = suggestions_repository
        self.task_service = task_service

    async def accept_and_materialize(self, candidate_id: str) -> MaterializedTaskCandidateResult:
        """
        Accept a task candidate and deterministically materialize it into a real task.

        Behavior:
        - missing candidate -> NotFoundError
        - pending candidate -> create one task, store linkage, mark accepted
        - accepted + linked candidate -> return existing materialization idempotently
        - dismissed candidate -> do not materialize; keep explicit lifecycle semantics
        """
        candidate = await self.suggestions_repository.get_task_candidate_by_id(candidate_id)
        if candidate is None:
            raise NotFoundError("Task candidate not found", {"candidate_id": candidate_id})

        if candidate.status == SuggestionStatus.DISMISSED:
            raise ValueError("Dismissed task candidate cannot be accepted")

        if candidate.materialized_task_id:
            task = await self.task_service.get_task(candidate.materialized_task_id)
            if candidate.status != SuggestionStatus.ACCEPTED:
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

        task = await self.task_service.create_task(
            title=candidate.text,
            description=candidate.reason_summary,
            priority=_PRIORITY_MAP[candidate.priority.value],
            estimated_duration_minutes=candidate.estimated_duration_minutes,
        )

        await self.suggestions_repository.update_task_candidate_materialization(
            candidate_id=candidate.id,
            status=SuggestionStatus.ACCEPTED,
            materialized_task_id=task.id,
        )
        candidate = await self.suggestions_repository.get_task_candidate_by_id(candidate.id)

        return MaterializedTaskCandidateResult(
            candidate=candidate,
            task_id=task.id,
            task_created=True,
        )
