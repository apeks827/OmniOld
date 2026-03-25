"""Adaptation candidate materialization service for adaptive suggestions."""

from __future__ import annotations

from datetime import datetime

from opti.core.errors import ConflictError, NotFoundError
from opti.domains.calendar.service import CalendarService
from opti.domains.suggestions.models import (
    AdaptationActionType,
    AppliedAdaptationResult,
    MaterializedAdaptationCandidateResult,
    SuggestionStatus,
)
from opti.domains.suggestions.repository import SuggestionsRepository


class AdaptationCandidateService:
    """Explicit acceptance/materialization flow for adaptation candidates."""

    def __init__(
        self,
        suggestions_repository: SuggestionsRepository,
        calendar_service: CalendarService,
    ) -> None:
        self.suggestions_repository = suggestions_repository
        self.calendar_service = calendar_service

    async def accept_and_materialize(self, candidate_id: str) -> MaterializedAdaptationCandidateResult:
        """
        Accept an adaptation candidate and deterministically materialize it.

        Behavior:
        - missing candidate -> NotFoundError
        - dismissed candidate -> ConflictError
        - accepted + applied candidate -> return existing result idempotently
        - unsupported/no structured action spec -> ConflictError
        - supported action -> create exactly one mutation and store audit/linkage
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

        if candidate.action_spec is None:
            raise ConflictError(
                "Adaptation candidate cannot be materialized because it has no structured action spec",
                {"candidate_id": candidate_id, "candidate_kind": candidate.candidate_kind.value},
            )

        if candidate.action_spec.action_type != AdaptationActionType.CREATE_CALENDAR_SLOT:
            raise ConflictError(
                "Unsupported adaptation action type",
                {
                    "candidate_id": candidate_id,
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
                {"candidate_id": candidate_id, "error": str(exc)},
            ) from exc

        connection = self.suggestions_repository.connection

        try:
            await connection.execute("BEGIN")

            slot = await self.calendar_service.create_slot(
                title=title,
                description=description,
                start_time=start_time,
                end_time=end_time,
                location=location,
                all_day=all_day,
                commit=False,
            )

            applied_result = AppliedAdaptationResult(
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
