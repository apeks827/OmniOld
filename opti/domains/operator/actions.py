"""Bounded operator action execution for shared Telegram/WebApp surfaces."""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, model_validator

from opti.core.errors import ConflictError, NotFoundError, ValidationError
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.calendar.service import CalendarService
from opti.domains.inbox.models import InboxItemStatus
from opti.domains.inbox.service import InboxService
from opti.domains.suggestions.adaptation_candidate_service import AdaptationCandidateService
from opti.domains.suggestions.enrichment import TaskEnrichmentService
from opti.domains.suggestions.models import SuggestionStatus
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.suggestions.task_candidate_service import TaskCandidateService
from opti.domains.tasks.models import TaskStatus
from opti.domains.tasks.service import TaskService


class OperatorActionName(str, Enum):
    TASK_COMPLETE = "task.complete"
    INBOX_DISCARD = "inbox.discard"
    SUGGESTION_TASK_CANDIDATE_SET_STATUS = "suggestion.task_candidate.set_status"
    SUGGESTION_ADAPTATION_CANDIDATE_SET_STATUS = "suggestion.adaptation_candidate.set_status"


class OperatorActionTargetType(str, Enum):
    TASK = "task"
    INBOX_ITEM = "inbox_item"
    TASK_CANDIDATE = "task_candidate"
    ADAPTATION_CANDIDATE = "adaptation_candidate"


class OperatorActionExecutionStatus(str, Enum):
    APPLIED = "applied"
    NOOP = "noop"


class OperatorSuggestionDesiredStatus(str, Enum):
    ACCEPTED = "accepted"
    DISMISSED = "dismissed"


class OperatorActionRequest(BaseModel):
    action: OperatorActionName
    target_type: OperatorActionTargetType
    target_id: str = Field(min_length=1)
    payload: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_payload_shape(self) -> "OperatorActionRequest":
        allowed_payload_keys = {
            OperatorActionName.TASK_COMPLETE: set(),
            OperatorActionName.INBOX_DISCARD: set(),
            OperatorActionName.SUGGESTION_TASK_CANDIDATE_SET_STATUS: {"status"},
            OperatorActionName.SUGGESTION_ADAPTATION_CANDIDATE_SET_STATUS: {"status"},
        }[self.action]

        extra_keys = set(self.payload.keys()) - allowed_payload_keys
        if extra_keys:
            extras = ", ".join(sorted(extra_keys))
            raise ValueError(f"Unexpected payload keys for action '{self.action.value}': {extras}")

        requires_status = self.action in {
            OperatorActionName.SUGGESTION_TASK_CANDIDATE_SET_STATUS,
            OperatorActionName.SUGGESTION_ADAPTATION_CANDIDATE_SET_STATUS,
        }
        if requires_status:
            if "status" not in self.payload:
                raise ValueError(f"Action '{self.action.value}' requires payload.status")
            try:
                OperatorSuggestionDesiredStatus(str(self.payload["status"]))
            except ValueError as exc:
                raise ValueError("payload.status must be one of: accepted, dismissed") from exc
        elif self.payload:
            raise ValueError(f"Action '{self.action.value}' does not accept payload")

        return self


class OperatorActionResult(BaseModel):
    status: OperatorActionExecutionStatus
    action: OperatorActionName
    target_type: OperatorActionTargetType
    target_id: str
    detail: Optional[str] = None
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    applied_result: Optional[dict[str, Any]] = None


class OperatorActionResponse(BaseModel):
    ok: bool = True
    result: OperatorActionResult


class OperatorActionService:
    """Small bounded executor for explicit operator actions only."""

    def __init__(
        self,
        *,
        task_service: TaskService,
        inbox_service: InboxService,
        suggestions_repository: SuggestionsRepository,
        calendar_service: CalendarService,
        enrichment_service: TaskEnrichmentService,
    ) -> None:
        self.task_service = task_service
        self.inbox_service = inbox_service
        self.suggestions_repository = suggestions_repository
        self.calendar_service = calendar_service
        self.enrichment_service = enrichment_service

    async def execute(self, request: OperatorActionRequest) -> OperatorActionResult:
        self._validate_action_target_combination(request)

        if request.action == OperatorActionName.TASK_COMPLETE:
            return await self._complete_task(request)
        if request.action == OperatorActionName.INBOX_DISCARD:
            return await self._discard_inbox_item(request)
        if request.action == OperatorActionName.SUGGESTION_TASK_CANDIDATE_SET_STATUS:
            return await self._set_task_candidate_status(request)
        if request.action == OperatorActionName.SUGGESTION_ADAPTATION_CANDIDATE_SET_STATUS:
            return await self._set_adaptation_candidate_status(request)
        raise ValidationError("Unsupported operator action")

    @staticmethod
    def _validate_action_target_combination(request: OperatorActionRequest) -> None:
        expected_target = {
            OperatorActionName.TASK_COMPLETE: OperatorActionTargetType.TASK,
            OperatorActionName.INBOX_DISCARD: OperatorActionTargetType.INBOX_ITEM,
            OperatorActionName.SUGGESTION_TASK_CANDIDATE_SET_STATUS: (
                OperatorActionTargetType.TASK_CANDIDATE
            ),
            OperatorActionName.SUGGESTION_ADAPTATION_CANDIDATE_SET_STATUS: (
                OperatorActionTargetType.ADAPTATION_CANDIDATE
            ),
        }[request.action]

        if request.target_type != expected_target:
            raise ValidationError(
                f"Action '{request.action.value}' requires target_type '{expected_target.value}'",
                {
                    "action": request.action.value,
                    "target_type": request.target_type.value,
                    "expected_target_type": expected_target.value,
                },
            )

    async def _complete_task(self, request: OperatorActionRequest) -> OperatorActionResult:
        task = await self.task_service.get_task(request.target_id)
        if task.status == TaskStatus.COMPLETED:
            return OperatorActionResult(
                status=OperatorActionExecutionStatus.NOOP,
                action=request.action,
                target_type=request.target_type,
                target_id=request.target_id,
                detail="Task already completed",
                entity_type="task",
                entity_id=task.id,
            )

        task = await self.task_service.complete_task(request.target_id)
        return OperatorActionResult(
            status=OperatorActionExecutionStatus.APPLIED,
            action=request.action,
            target_type=request.target_type,
            target_id=request.target_id,
            detail="Task completed",
            entity_type="task",
            entity_id=task.id,
        )

    async def _discard_inbox_item(self, request: OperatorActionRequest) -> OperatorActionResult:
        item = await self.inbox_service.get_item(request.target_id)
        if item.status == InboxItemStatus.DISCARDED:
            return OperatorActionResult(
                status=OperatorActionExecutionStatus.NOOP,
                action=request.action,
                target_type=request.target_type,
                target_id=request.target_id,
                detail="Inbox item already discarded",
                entity_type="inbox_item",
                entity_id=item.id,
            )

        item = await self.inbox_service.discard_item(request.target_id)
        return OperatorActionResult(
            status=OperatorActionExecutionStatus.APPLIED,
            action=request.action,
            target_type=request.target_type,
            target_id=request.target_id,
            detail="Inbox item discarded",
            entity_type="inbox_item",
            entity_id=item.id,
        )

    async def _set_task_candidate_status(
        self,
        request: OperatorActionRequest,
    ) -> OperatorActionResult:
        desired_status = OperatorSuggestionDesiredStatus(str(request.payload["status"]))
        candidate = await self.suggestions_repository.get_task_candidate_by_id(request.target_id)
        if candidate is None:
            raise NotFoundError(
                "Task candidate not found",
                {"candidate_id": request.target_id},
            )

        if desired_status == OperatorSuggestionDesiredStatus.DISMISSED:
            if candidate.status == SuggestionStatus.DISMISSED:
                return OperatorActionResult(
                    status=OperatorActionExecutionStatus.NOOP,
                    action=request.action,
                    target_type=request.target_type,
                    target_id=request.target_id,
                    detail="Task candidate already dismissed",
                    entity_type="task_candidate",
                    entity_id=candidate.id,
                )
            if candidate.status == SuggestionStatus.ACCEPTED:
                raise ConflictError(
                    "Accepted task candidate cannot be dismissed",
                    {"candidate_id": candidate.id, "status": candidate.status.value},
                )

            await self.suggestions_repository.update_task_candidate_status(
                candidate.id,
                SuggestionStatus.DISMISSED,
            )
            return OperatorActionResult(
                status=OperatorActionExecutionStatus.APPLIED,
                action=request.action,
                target_type=request.target_type,
                target_id=request.target_id,
                detail="Task candidate dismissed",
                entity_type="task_candidate",
                entity_id=candidate.id,
            )

        materialization_service = TaskCandidateService(
            suggestions_repository=self.suggestions_repository,
            task_service=self.task_service,
            enrichment_service=self.enrichment_service,
        )
        try:
            result = await materialization_service.accept_and_materialize(candidate.id)
        except ValueError as exc:
            raise ConflictError(
                str(exc),
                {"candidate_id": candidate.id, "status": candidate.status.value},
            ) from exc
        return OperatorActionResult(
            status=(
                OperatorActionExecutionStatus.APPLIED
                if result.task_created
                else OperatorActionExecutionStatus.NOOP
            ),
            action=request.action,
            target_type=request.target_type,
            target_id=request.target_id,
            detail=(
                "Task candidate accepted and materialized"
                if result.task_created
                else "Task candidate already accepted"
            ),
            entity_type="task",
            entity_id=result.task_id,
            applied_result={
                "candidate_id": result.candidate.id,
                "candidate_status": result.candidate.status.value,
                "task_created": result.task_created,
                "task_id": result.task_id,
            },
        )

    async def _set_adaptation_candidate_status(
        self,
        request: OperatorActionRequest,
    ) -> OperatorActionResult:
        desired_status = OperatorSuggestionDesiredStatus(str(request.payload["status"]))
        candidate = await self.suggestions_repository.get_adaptation_candidate_by_id(
            request.target_id
        )
        if candidate is None:
            raise NotFoundError(
                "Adaptation candidate not found",
                {"candidate_id": request.target_id},
            )

        if desired_status == OperatorSuggestionDesiredStatus.DISMISSED:
            if candidate.status == SuggestionStatus.DISMISSED:
                return OperatorActionResult(
                    status=OperatorActionExecutionStatus.NOOP,
                    action=request.action,
                    target_type=request.target_type,
                    target_id=request.target_id,
                    detail="Adaptation candidate already dismissed",
                    entity_type="adaptation_candidate",
                    entity_id=candidate.id,
                )
            if candidate.status == SuggestionStatus.ACCEPTED:
                raise ConflictError(
                    "Accepted adaptation candidate cannot be dismissed",
                    {"candidate_id": candidate.id, "status": candidate.status.value},
                )
            if not candidate.is_materializable:
                # Dismissal is still valid for non-materializable pending candidates.
                pass

            await self.suggestions_repository.update_adaptation_status(
                candidate.id,
                SuggestionStatus.DISMISSED,
            )
            return OperatorActionResult(
                status=OperatorActionExecutionStatus.APPLIED,
                action=request.action,
                target_type=request.target_type,
                target_id=request.target_id,
                detail="Adaptation candidate dismissed",
                entity_type="adaptation_candidate",
                entity_id=candidate.id,
            )

        materialization_service = AdaptationCandidateService(
            suggestions_repository=self.suggestions_repository,
            calendar_service=self.calendar_service,
            task_service=self.task_service,
        )
        result = await materialization_service.accept_and_materialize(candidate.id)
        return OperatorActionResult(
            status=(
                OperatorActionExecutionStatus.APPLIED
                if result.mutation_applied
                else OperatorActionExecutionStatus.NOOP
            ),
            action=request.action,
            target_type=request.target_type,
            target_id=request.target_id,
            detail=(
                "Adaptation candidate accepted and materialized"
                if result.mutation_applied
                else "Adaptation candidate already accepted"
            ),
            entity_type=result.applied_entity_type,
            entity_id=result.applied_entity_id,
            applied_result={
                "candidate_id": result.candidate.id,
                "candidate_status": result.candidate.status.value,
                "mutation_applied": result.mutation_applied,
                "applied_entity_type": result.applied_entity_type,
                "applied_entity_id": result.applied_entity_id,
                "applied_result": result.applied_result,
            },
        )


def build_operator_action_service(connection) -> OperatorActionService:
    """Construct operator action service from a shared DB connection."""
    from opti.domains.inbox.repository import InboxRepository
    from opti.domains.tasks.repository import TaskRepository

    from opti.core.llm_service import LLMService

    task_service = TaskService(TaskRepository(connection))
    inbox_service = InboxService(InboxRepository(connection))
    suggestions_repository = SuggestionsRepository(connection)
    calendar_service = CalendarService(CalendarRepository(connection))
    enrichment_service = TaskEnrichmentService(LLMService())
    return OperatorActionService(
        task_service=task_service,
        inbox_service=inbox_service,
        suggestions_repository=suggestions_repository,
        calendar_service=calendar_service,
        enrichment_service=enrichment_service,
    )
