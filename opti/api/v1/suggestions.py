"""API router for adaptive suggestions (Phase 7)."""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from opti.core.db import get_db_connection
from opti.core.errors import ConflictError, NotFoundError
from opti.core.llm_service import LLMService
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.calendar.service import CalendarService
from opti.domains.suggestions.adaptation_candidate_service import AdaptationCandidateService
from opti.domains.suggestions.attachment_detection_service import AttachmentDetectionService
from opti.domains.suggestions.grouping_service import GroupingService
from opti.domains.suggestions.models import CandidateKind, SuggestionStatus
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.suggestions.service import PlanExplanationService
from opti.domains.suggestions.task_candidate_service import TaskCandidateService
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService

router = APIRouter(prefix="/suggestions", tags=["suggestions"])
logger = logging.getLogger(__name__)


def _serialize_adaptation_candidate(candidate):
    return {
        "id": candidate.id,
        "candidate_kind": candidate.candidate_kind.value,
        "target_ref": candidate.target_ref,
        "proposed_change": candidate.proposed_change,
        "reason_summary": candidate.reason_summary,
        "status": candidate.status.value,
        "can_accept": candidate.can_accept,
        "action_spec": candidate.action_spec.model_dump() if candidate.action_spec else None,
        "applied_entity_type": candidate.applied_entity_type,
        "applied_entity_id": candidate.applied_entity_id,
        "applied_result": candidate.applied_result.model_dump()
        if candidate.applied_result
        else None,
        "applied_at": candidate.applied_at.isoformat() if candidate.applied_at else None,
        "created_at": candidate.created_at.isoformat(),
    }


def _serialize_duplicate_warning(duplicate_warning):
    if duplicate_warning is None:
        return None

    return {
        "detected": duplicate_warning.detected,
        "similar_tasks": [
            {
                "id": task.id,
                "title": task.title,
                "created_at": task.created_at.isoformat(),
                "similarity_score": task.similarity_score,
            }
            for task in duplicate_warning.similar_tasks
        ],
    }


def _serialize_task_candidate(candidate):
    return {
        "id": candidate.id,
        "text": candidate.text,
        "priority": candidate.priority.value,
        "reason_summary": candidate.reason_summary,
        "status": candidate.status.value,
        "materialized_task_id": candidate.materialized_task_id,
        "estimated_duration_minutes": candidate.estimated_duration_minutes,
        "tags": candidate.tags,
        "placement_json": candidate.placement_json,
        "created_at": candidate.created_at.isoformat(),
    }


def _serialize_attachment_opportunity(opportunity):
    """Serialize AttachmentOpportunity for API response (Stage 13 Phase 2)."""
    return {
        "candidate_id": opportunity.candidate_id,
        "attachment_type": opportunity.attachment_type.value,
        "confidence": opportunity.confidence,
        "target_task_id": opportunity.target_task_id,
        "target_task_title": opportunity.target_task_title,
        "group_id": opportunity.group_id,
        "group_reason": opportunity.group_reason,
        "reason": opportunity.reason,
    }


def _serialize_task_candidate_group(group):
    """Serialize TaskCandidateGroup for API response (Stage 13 Phase 4)."""
    return {
        "group_id": group.group_id,
        "group_type": group.group_type,
        "candidate_ids": group.candidate_ids,
        "group_reason": group.group_reason,
    }


def _serialize_review(review):
    return {
        "id": review.id,
        "date": review.date,
        "summary_text": review.summary_text,
        "primary_bottleneck": review.primary_bottleneck.value,
        "contributing_factors": [f.value for f in review.contributing_factors],
        "evidence_refs": review.evidence_refs,
        "created_at": review.created_at.isoformat(),
    }


def _serialize_execution_explanation(execution_explanation):
    return {
        "summary_text": execution_explanation.summary_text,
        "primary_bottleneck": execution_explanation.primary_bottleneck.value,
        "contributing_factors": [f.value for f in execution_explanation.contributing_factors],
        "evidence_refs": execution_explanation.evidence_refs,
    }


def _adaptation_acceptance_detail(candidate):
    if candidate.can_accept:
        return {
            "can_accept": True,
            "reason_code": None,
            "reason_text": None,
        }

    if candidate.status == SuggestionStatus.DISMISSED:
        return {
            "can_accept": False,
            "reason_code": "dismissed",
            "reason_text": {
                "ru": "Эта адаптация уже отклонена и больше не может быть принята.",
                "en": "This adaptation has already been dismissed and can no longer be accepted.",
            },
        }

    if candidate.status == SuggestionStatus.ACCEPTED:
        return {
            "can_accept": False,
            "reason_code": "already_accepted",
            "reason_text": {
                "ru": "Эта адаптация уже принята.",
                "en": "This adaptation has already been accepted.",
            },
        }

    if candidate.candidate_kind == CandidateKind.REDUCE_SCOPE:
        return {
            "can_accept": False,
            "reason_code": "reduce_scope_unavailable",
            "reason_text": {
                "ru": "Эту адаптацию сейчас нельзя применить автоматически.",
                "en": "This adaptation cannot be applied automatically right now.",
            },
        }

    if candidate.action_spec is None:
        return {
            "can_accept": False,
            "reason_code": "not_materializable",
            "reason_text": {
                "ru": (
                    "Эту адаптацию пока нельзя принять автоматически — "
                    "для неё нет структурированного действия."
                ),
                "en": (
                    "This adaptation cannot be accepted automatically yet "
                    "because it has no structured action."
                ),
            },
        }

    return {
        "can_accept": False,
        "reason_code": "not_materializable",
        "reason_text": {
            "ru": "Эту адаптацию пока нельзя принять автоматически.",
            "en": "This adaptation cannot be accepted automatically yet.",
        },
    }


def _serialize_adaptation_candidate_with_acceptance(candidate):
    data = _serialize_adaptation_candidate(candidate)
    data["acceptance"] = _adaptation_acceptance_detail(candidate)
    data["can_accept"] = data["acceptance"]["can_accept"]
    return data


def _reject_non_materializable_pending_adaptation_accept(candidate):
    from opti.domains.suggestions.models import SuggestionStatus

    if candidate.status != SuggestionStatus.PENDING:
        return
    if candidate.is_materializable:
        return

    detail = _adaptation_acceptance_detail(candidate)
    raise HTTPException(
        status_code=409,
        detail={
            "code": detail["reason_code"] or "adaptation_cannot_be_accepted",
            "message": detail["reason_text"]["en"]
            if detail["reason_text"]
            else "Adaptation candidate cannot be accepted",
            "message_ru": detail["reason_text"]["ru"] if detail["reason_text"] else None,
        },
    )


def _is_adaptation_candidate_materializable(candidate) -> bool:
    return candidate.can_accept


def _serialize_adaptation_candidate_response(candidate):
    return _serialize_adaptation_candidate_with_acceptance(candidate)


def _serialize_adaptation_candidates(candidates):
    return [_serialize_adaptation_candidate_response(candidate) for candidate in candidates]


async def _serialize_task_candidates(candidates, db=None):
    serialized = [_serialize_task_candidate(candidate) for candidate in candidates]

    # Stage 13 Phase 2: Add attachment opportunities when DB is available
    if db is not None and candidates:
        try:
            task_repo = TaskRepository(db)
            all_tasks = await task_repo.list_tasks(limit=200)
            existing_tasks = [
                task for task in all_tasks if task.status.value in ("pending", "in_progress")
            ]

            # Stage 13 Phase 4: Fetch calendar events for event_attached detection
            calendar_events = await _fetch_calendar_events_for_candidates(candidates, db)

            attachment_service = AttachmentDetectionService()
            candidate_dicts = [
                {
                    "id": c.id,
                    "text": c.text,
                    "tags": c.tags,
                    "estimated_duration_minutes": c.estimated_duration_minutes,
                }
                for c in candidates
            ]
            opportunities = await attachment_service.detect_attachment_opportunities(
                candidates=candidate_dicts,
                existing_tasks=existing_tasks,
                calendar_events=calendar_events,
            )
            opportunities_by_candidate = {}
            for opp in opportunities:
                opportunities_by_candidate.setdefault(opp.candidate_id, []).append(opp)

            for item in serialized:
                item["attachment_opportunities"] = [
                    _serialize_attachment_opportunity(opp)
                    for opp in opportunities_by_candidate.get(item["id"], [])
                ]
        except Exception:
            # Keep listing bounded and non-failing if attachment detection errors
            for item in serialized:
                item.setdefault("attachment_opportunities", [])
    else:
        for item in serialized:
            item.setdefault("attachment_opportunities", [])

    return serialized


async def _compute_task_candidate_groups(candidates, db=None):
    """Compute task candidate groups for Stage 13 Phase 4."""
    if db is None or not candidates:
        return []

    try:
        task_repo = TaskRepository(db)
        all_tasks = await task_repo.list_tasks(limit=200)
        existing_tasks = [
            task for task in all_tasks if task.status.value in ("pending", "in_progress")
        ]

        calendar_events = await _fetch_calendar_events_for_candidates(candidates, db)

        attachment_service = AttachmentDetectionService()
        candidate_dicts = [
            {
                "id": c.id,
                "text": c.text,
                "tags": c.tags,
                "estimated_duration_minutes": c.estimated_duration_minutes,
            }
            for c in candidates
        ]
        opportunities = await attachment_service.detect_attachment_opportunities(
            candidates=candidate_dicts,
            existing_tasks=existing_tasks,
            calendar_events=calendar_events,
        )

        grouping_service = GroupingService(attachment_detection_service=attachment_service)
        groups = await grouping_service.compute_candidate_groups(opportunities)

        return groups
    except Exception as e:
        # Fail-open: grouping is presentation metadata only
        logger.warning("Task candidate grouping failed: %s", e, exc_info=True)
        return []


async def _fetch_calendar_events_for_candidates(candidates, db=None):
    """Fetch same-day calendar events for candidates' review date.

    Event-attached grouping is presentation metadata only, so this helper stays
    bounded and fail-open: it derives the review date from the first candidate,
    fetches overlapping calendar slots for that day, and maps them into the
    minimal shape expected by AttachmentDetectionService.
    """
    if db is None or not candidates:
        return []

    review_id = getattr(candidates[0], "review_id", None)
    if not review_id:
        return []

    suggestions_repo = SuggestionsRepository(db)
    review = await suggestions_repo.get_daily_review_by_id(review_id)
    if review is None:
        return []

    from datetime import datetime, timedelta

    start_of_day = datetime.fromisoformat(review.date).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    end_of_day = start_of_day + timedelta(days=1)

    calendar_repo = CalendarRepository(db)
    slots = await calendar_repo.list_slots(
        start_date=start_of_day,
        end_date=end_of_day,
        limit=200,
        offset=0,
    )

    return [{"id": slot.id, "title": slot.title} for slot in slots]


async def _serialize_daily_review_payload(review, adaptation_candidates, task_candidates, db=None):
    # Stage 13 Phase 4: Compute task candidate groups
    task_candidate_groups = await _compute_task_candidate_groups(task_candidates, db=db)

    return {
        "review": _serialize_review(review),
        "adaptation_candidates": _serialize_adaptation_candidates(adaptation_candidates),
        "task_candidates": await _serialize_task_candidates(task_candidates, db=db),
        "task_candidate_groups": [
            _serialize_task_candidate_group(g) for g in task_candidate_groups
        ],
    }


def _serialize_generate_review_payload(payload):
    return {
        "execution_explanation": _serialize_execution_explanation(payload.execution_explanation),
        "adaptation_candidates": payload.adaptation_candidates,
        "task_candidates": payload.task_candidates,
    }


def _serialize_materialized_adaptation_result(result):
    return {
        "message": "Adaptation candidate accepted and materialized successfully",
        "candidate": _serialize_adaptation_candidate_response(result.candidate),
        "applied_entity_type": result.applied_entity_type,
        "applied_entity_id": result.applied_entity_id,
        "applied_result": result.applied_result,
        "mutation_applied": result.mutation_applied,
    }


def _serialize_day_context_warning(warning):
    if warning is None:
        return None
    return {
        "detected": warning.detected,
        "reason": warning.reason,
        "suggestion": warning.suggestion,
    }


def _serialize_materialized_task_result(result):
    return {
        "message": "Task candidate accepted and materialized successfully",
        "candidate": _serialize_task_candidate(result.candidate),
        "task_id": result.task_id,
        "task_created": result.task_created,
        "duplicate_warning": _serialize_duplicate_warning(result.duplicate_warning),
        "materialization_option": result.materialization_option.value
        if result.materialization_option
        else None,
        "recommended_option": result.recommended_option.value
        if result.recommended_option
        else None,
        "attachment_opportunities": [
            _serialize_attachment_opportunity(opp)
            for opp in (result.attachment_opportunities or [])
        ],
        "day_context_warning": _serialize_day_context_warning(result.day_context_warning),
    }


def _fetch_adaptation_candidate_or_404(suggestions_repo, candidate_id: str):
    return suggestions_repo.get_adaptation_candidate_by_id(candidate_id)


def _fetch_task_candidate_or_404(suggestions_repo, candidate_id: str):
    return suggestions_repo.get_task_candidate_by_id(candidate_id)


def _serialize_review_candidates_only(candidates):
    return _serialize_adaptation_candidates(candidates)


async def _serialize_review_task_candidates_only(candidates, db=None):
    return await _serialize_task_candidates(candidates, db=db)


def _serialize_status_only_response():
    return {"message": "Status updated successfully"}


def _http_400_invalid_status():
    raise HTTPException(status_code=400, detail="Invalid status value")


def _http_404_daily_review_not_found():
    raise HTTPException(status_code=404, detail="Daily review not found")


def _http_404_adaptation_candidate_not_found():
    raise HTTPException(status_code=404, detail="Adaptation candidate not found")


def _http_404_task_candidate_not_found():
    raise HTTPException(status_code=404, detail="Task candidate not found")


def _http_500_generate_failed(e: Exception):
    raise HTTPException(status_code=500, detail=f"Failed to generate suggestions: {str(e)}")


def _http_500_review_failed(e: Exception):
    raise HTTPException(status_code=500, detail=f"Failed to retrieve review: {str(e)}")


def _http_500_update_failed(e: Exception):
    raise HTTPException(status_code=500, detail=f"Failed to update status: {str(e)}")


def _http_500_list_adaptation_failed(e: Exception):
    raise HTTPException(status_code=500, detail=f"Failed to list adaptation candidates: {str(e)}")


def _http_500_list_task_failed(e: Exception):
    raise HTTPException(status_code=500, detail=f"Failed to list task candidates: {str(e)}")


def _is_invalid_status_error(detail: str) -> bool:
    return "Invalid" in detail or "not a valid" in detail


def _map_accept_conflict_detail(detail):
    return detail


def _map_task_accept_conflict_detail(detail):
    return detail


def _ensure_status_filter(status: Optional[str]):
    from opti.domains.suggestions.models import SuggestionStatus

    if not status:
        return None

    try:
        return SuggestionStatus(status)
    except ValueError:
        _http_400_invalid_status()


def _init_suggestions_repo(db):
    return SuggestionsRepository(db)


def _init_calendar_service(db):
    return CalendarService(CalendarRepository(db))


def _init_task_service(db):
    return TaskService(TaskRepository(db))


def _init_adaptation_materialization_service(suggestions_repo, db):
    return AdaptationCandidateService(
        suggestions_repository=suggestions_repo,
        calendar_service=_init_calendar_service(db),
        task_service=_init_task_service(db),
    )


def _init_task_materialization_service(suggestions_repo, db):
    from opti.core.llm_service import LLMService
    from opti.domains.suggestions.enrichment import TaskEnrichmentService

    llm_service = LLMService()
    enrichment_service = TaskEnrichmentService(llm_service)
    return TaskCandidateService(
        suggestions_repository=suggestions_repo,
        task_service=_init_task_service(db),
        enrichment_service=enrichment_service,
        calendar_repository=CalendarRepository(db),
    )


def _build_generate_service(db):
    suggestions_repo = SuggestionsRepository(db)
    task_repo = TaskRepository(db)
    calendar_repo = CalendarRepository(db)
    llm_service = LLMService()

    return PlanExplanationService(
        suggestions_repo=suggestions_repo,
        task_repo=task_repo,
        calendar_repo=calendar_repo,
        llm_service=llm_service,
    )


def _detail_message(detail) -> str:
    if isinstance(detail, dict):
        return detail.get("message") or "Request failed"
    return str(detail)


def _serialize_generated_adaptation_candidates(candidates):
    """Serialize generated adaptation candidates from payload dicts to API response format."""
    from opti.domains.suggestions.models import (
        AdaptationActionSpec,
        AdaptationCandidate,
        CandidateKind,
        SuggestionStatus,
    )

    result = []
    for c in candidates:
        # Convert dict to AdaptationCandidate model for consistent serialization
        action_spec = None
        if c.get("action_spec"):
            action_spec = AdaptationActionSpec.model_validate(c["action_spec"])

        candidate = AdaptationCandidate(
            id="pending",  # Not yet persisted
            review_id="pending",
            candidate_kind=CandidateKind(c["candidate_kind"]),
            target_ref=c.get("target_ref"),
            proposed_change=c["proposed_change"],
            reason_summary=c["reason_summary"],
            status=SuggestionStatus.PENDING,
            action_spec=action_spec,
        )

        result.append(_serialize_adaptation_candidate_with_acceptance(candidate))

    return result


def _serialize_generated_task_candidates(candidates):
    return candidates


def _serialize_generated_payload(payload):
    return {
        "execution_explanation": _serialize_execution_explanation(payload.execution_explanation),
        "adaptation_candidates": _serialize_generated_adaptation_candidates(
            payload.adaptation_candidates
        ),
        "task_candidates": _serialize_generated_task_candidates(payload.task_candidates),
    }


async def _serialize_stored_review(review, adaptation_candidates, task_candidates, db=None):
    return await _serialize_daily_review_payload(
        review, adaptation_candidates, task_candidates, db=db
    )


async def _serialize_generated_payload_from_stored_review(
    review,
    adaptation_candidates,
    task_candidates,
    db=None,
):
    task_candidate_groups = await _compute_task_candidate_groups(task_candidates, db=db)
    return {
        "execution_explanation": _serialize_execution_explanation(review),
        "adaptation_candidates": _serialize_adaptation_candidates(adaptation_candidates),
        "task_candidates": await _serialize_task_candidates(task_candidates, db=db),
        "task_candidate_groups": [
            _serialize_task_candidate_group(g) for g in task_candidate_groups
        ],
    }


def _adaptation_accept_conflict_http(candidate):
    _reject_non_materializable_pending_adaptation_accept(candidate)


def _build_acceptance_rejection_detail(candidate):
    return _adaptation_acceptance_detail(candidate)


def _serialize_candidate_acceptance(candidate):
    return _adaptation_acceptance_detail(candidate)


def _pending_adaptation_accept_enabled(candidate):
    return candidate.can_accept


def _serialize_materialized_candidate(candidate):
    return _serialize_adaptation_candidate_response(candidate)


def _serialize_review_candidate(candidate):
    return _serialize_adaptation_candidate_response(candidate)


def _serialize_adaptation_candidate_list_item(candidate):
    return _serialize_adaptation_candidate_response(candidate)


def _serialize_adaptation_candidate_detail(candidate):
    return _serialize_adaptation_candidate_response(candidate)


def _serialize_adaptation_candidate_accept_response(result):
    return _serialize_materialized_adaptation_result(result)


def _serialize_task_candidate_accept_response(result):
    return _serialize_materialized_task_result(result)


def _status_update_message():
    return {"message": "Status updated successfully"}


def _generated_review_payload(payload):
    return _serialize_generated_payload(payload)


async def _stored_review_payload(review, adaptation_candidates, task_candidates, db=None):
    return await _serialize_stored_review(review, adaptation_candidates, task_candidates, db=db)


def _materialized_adaptation_payload(result):
    return _serialize_adaptation_candidate_accept_response(result)


def _materialized_task_payload(result):
    return _serialize_task_candidate_accept_response(result)


def _list_adaptation_payload(candidates):
    return _serialize_adaptation_candidates(candidates)


async def _list_task_payload(candidates, db=None):
    return await _serialize_task_candidates(candidates, db=db)


def _status_value(status: str):
    from opti.domains.suggestions.models import SuggestionStatus

    return SuggestionStatus(status)


def _is_accepted_status(status) -> bool:
    from opti.domains.suggestions.models import SuggestionStatus

    return status == SuggestionStatus.ACCEPTED


def _build_adaptation_materialization_service(db, suggestions_repo):
    return AdaptationCandidateService(
        suggestions_repository=suggestions_repo,
        calendar_service=CalendarService(CalendarRepository(db)),
        task_service=TaskService(TaskRepository(db)),
    )


def _build_task_materialization_service(db, suggestions_repo):
    from opti.core.llm_service import LLMService
    from opti.domains.suggestions.enrichment import TaskEnrichmentService

    llm_service = LLMService()
    enrichment_service = TaskEnrichmentService(llm_service)
    return TaskCandidateService(
        suggestions_repository=suggestions_repo,
        task_service=TaskService(TaskRepository(db)),
        enrichment_service=enrichment_service,
    )


def _parse_status(status: str):
    from opti.domains.suggestions.models import SuggestionStatus

    return SuggestionStatus(status)


def _status_invalid(detail: str) -> bool:
    return "Invalid" in detail or "not a valid" in detail


def _task_status_invalid(detail: str) -> bool:
    return detail == "Invalid status value"


def _serialize_candidate_status_only(candidate):
    return _serialize_adaptation_candidate_response(candidate)


def _serialize_task_candidate_status_only(candidate):
    return _serialize_task_candidate(candidate)


async def _serialize_review_candidates(review, adaptation_candidates, task_candidates, db=None):
    return await _serialize_daily_review_payload(
        review, adaptation_candidates, task_candidates, db=db
    )


def _serialize_generate_response(payload):
    return _serialize_generated_payload(payload)


def _fetch_review_or_404(suggestions_repo, date: str):
    return suggestions_repo.get_daily_review_by_date(date)


@router.post("/daily-review/{date}")
async def generate_daily_review(
    date: str, language: Optional[str] = "ru", db=Depends(get_db_connection)
):
    """
    Generate adaptive suggestions for a specific date.

    Args:
        date: Date in YYYY-MM-DD format
        language: User language preference (ru or en)

    Returns:
        AdaptiveSuggestionsPayload with explanation and candidates
    """
    try:
        # Initialize repositories
        suggestions_repo = SuggestionsRepository(db)
        task_repo = TaskRepository(db)
        calendar_repo = CalendarRepository(db)
        llm_service = LLMService()

        # Initialize service
        service = PlanExplanationService(
            suggestions_repo=suggestions_repo,
            task_repo=task_repo,
            calendar_repo=calendar_repo,
            llm_service=llm_service,
        )

        # Generate and persist suggestions
        await service.generate_for_review(date, language)

        # Fetch the persisted review with real candidate IDs
        review = await suggestions_repo.get_daily_review_by_date(date)
        if not review:
            raise HTTPException(status_code=500, detail="Failed to persist review")

        adaptation_candidates = await suggestions_repo.list_adaptation_candidates(review.id)
        task_candidates = await suggestions_repo.list_task_candidates(review.id)

        # Return the generated payload shape expected by the API, but populated
        # from persisted entities so candidate IDs match the database.
        return await _serialize_generated_payload_from_stored_review(
            review,
            adaptation_candidates,
            task_candidates,
            db=db,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate suggestions: {str(e)}")


@router.get("/daily-review/{date}")
async def get_daily_review(date: str, db=Depends(get_db_connection)):
    """
    Retrieve existing daily review for a specific date.

    Args:
        date: Date in YYYY-MM-DD format

    Returns:
        DailyReview with associated candidates or 404 if not found
    """
    try:
        suggestions_repo = SuggestionsRepository(db)

        # Get review
        review = await suggestions_repo.get_daily_review_by_date(date)
        if not review:
            raise HTTPException(status_code=404, detail="Daily review not found")

        # Get candidates
        adaptation_candidates = await suggestions_repo.list_adaptation_candidates(review.id)
        task_candidates = await suggestions_repo.list_task_candidates(review.id)

        task_candidate_groups = await _compute_task_candidate_groups(task_candidates, db=db)

        return {
            "review": {
                "id": review.id,
                "date": review.date,
                "summary_text": review.summary_text,
                "primary_bottleneck": review.primary_bottleneck.value,
                "contributing_factors": [f.value for f in review.contributing_factors],
                "evidence_refs": review.evidence_refs,
                "created_at": review.created_at.isoformat(),
                "last_suggestions_generated_at": review.last_suggestions_generated_at.isoformat()
                if review.last_suggestions_generated_at
                else None,
                "orchestration_run_id": review.orchestration_run_id,
            },
            "adaptation_candidates": [
                {
                    "id": c.id,
                    "candidate_kind": c.candidate_kind.value,
                    "target_ref": c.target_ref,
                    "proposed_change": c.proposed_change,
                    "reason_summary": c.reason_summary,
                    "status": c.status.value,
                    "can_accept": c.can_accept,
                    "acceptance": _adaptation_acceptance_detail(c),
                    "action_spec": c.action_spec.model_dump() if c.action_spec else None,
                    "applied_entity_type": c.applied_entity_type,
                    "applied_entity_id": c.applied_entity_id,
                    "applied_result": c.applied_result.model_dump() if c.applied_result else None,
                    "applied_at": c.applied_at.isoformat() if c.applied_at else None,
                    "created_at": c.created_at.isoformat(),
                }
                for c in adaptation_candidates
            ],
            "task_candidates": await _serialize_task_candidates(task_candidates, db=db),
            "task_candidate_groups": [
                _serialize_task_candidate_group(g) for g in task_candidate_groups
            ],
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve review: {str(e)}")


@router.patch("/adaptation-candidates/{candidate_id}/status")
async def update_adaptation_status(candidate_id: str, status: str, db=Depends(get_db_connection)):
    """
    Update the status of an adaptation candidate.

    Explicit acceptance semantics:
    - accepted => materialize exactly one concrete mutation through the appropriate domain service
    - pending/dismissed => status-only lifecycle update
    """
    try:
        from opti.domains.suggestions.models import SuggestionStatus

        suggestions_repo = SuggestionsRepository(db)
        desired_status = SuggestionStatus(status)

        if desired_status == SuggestionStatus.ACCEPTED:
            candidate = await suggestions_repo.get_adaptation_candidate_by_id(candidate_id)
            if not candidate:
                raise HTTPException(status_code=404, detail="Adaptation candidate not found")
            _reject_non_materializable_pending_adaptation_accept(candidate)

            calendar_service = CalendarService(CalendarRepository(db))
            materialization_service = AdaptationCandidateService(
                suggestions_repository=suggestions_repo,
                calendar_service=calendar_service,
                task_service=TaskService(TaskRepository(db)),
            )
            result = await materialization_service.accept_and_materialize(candidate_id)
            return {
                "message": "Adaptation candidate accepted and materialized successfully",
                "candidate": {
                    "id": result.candidate.id,
                    "review_id": result.candidate.review_id,
                    "candidate_kind": result.candidate.candidate_kind.value,
                    "target_ref": result.candidate.target_ref,
                    "proposed_change": result.candidate.proposed_change,
                    "reason_summary": result.candidate.reason_summary,
                    "status": result.candidate.status.value,
                    "can_accept": result.candidate.can_accept,
                    "acceptance": _adaptation_acceptance_detail(result.candidate),
                    "action_spec": result.candidate.action_spec.model_dump()
                    if result.candidate.action_spec
                    else None,
                    "applied_entity_type": result.candidate.applied_entity_type,
                    "applied_entity_id": result.candidate.applied_entity_id,
                    "applied_result": result.candidate.applied_result.model_dump()
                    if result.candidate.applied_result
                    else None,
                    "applied_at": result.candidate.applied_at.isoformat()
                    if result.candidate.applied_at
                    else None,
                    "created_at": result.candidate.created_at.isoformat(),
                },
                "applied_entity_type": result.applied_entity_type,
                "applied_entity_id": result.applied_entity_id,
                "applied_result": result.applied_result,
                "mutation_applied": result.mutation_applied,
            }

        await suggestions_repo.update_adaptation_status(candidate_id, desired_status)
        return {"message": "Status updated successfully"}

    except HTTPException:
        raise
    except ValueError as e:
        detail = str(e)
        if "Invalid" in detail or "not a valid" in detail:
            raise HTTPException(status_code=400, detail="Invalid status value")
        raise HTTPException(status_code=409, detail=detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update status: {str(e)}")


@router.patch("/task-candidates/{candidate_id}/status")
async def update_task_candidate_status(
    candidate_id: str,
    status: str,
    materialization_option: Optional[str] = None,
    attach_to_task_id: Optional[str] = None,
    db=Depends(get_db_connection),
):
    """
    Update the status of a task candidate.

    Explicit acceptance semantics:
    - accepted => materialize exactly one real task through the task domain service
    - pending/dismissed => status-only lifecycle update
    """
    try:
        from opti.domains.suggestions.models import SuggestionStatus

        suggestions_repo = SuggestionsRepository(db)
        desired_status = SuggestionStatus(status)

        if desired_status == SuggestionStatus.ACCEPTED:
            task_service = TaskService(TaskRepository(db))
            from opti.core.llm_service import LLMService
            from opti.domains.suggestions.enrichment import TaskEnrichmentService
            from opti.domains.suggestions.models import MaterializationOption

            llm_service = LLMService()
            enrichment_service = TaskEnrichmentService(llm_service)
            materialization_service = TaskCandidateService(
                suggestions_repository=suggestions_repo,
                task_service=task_service,
                enrichment_service=enrichment_service,
            )

            parsed_materialization_option = None
            if materialization_option is not None:
                try:
                    parsed_materialization_option = MaterializationOption(materialization_option)
                except ValueError:
                    raise HTTPException(
                        status_code=400, detail="Invalid materialization_option value"
                    )

            if (
                parsed_materialization_option == MaterializationOption.ATTACH_TO_TASK
                and not attach_to_task_id
            ):
                raise HTTPException(
                    status_code=400,
                    detail="attach_to_task_id is required for attach_to_task materialization",
                )

            result = await materialization_service.accept_and_materialize(
                candidate_id,
                materialization_option=parsed_materialization_option,
                attach_to_task_id=attach_to_task_id,
            )
            return _serialize_materialized_task_result(result)

        await suggestions_repo.update_task_candidate_status(candidate_id, desired_status)
        return {"message": "Status updated successfully"}

    except ValueError as e:
        detail = str(e)
        if "Invalid status value" in detail or "Invalid materialization_option" in detail:
            raise HTTPException(status_code=400, detail=detail)
        raise HTTPException(status_code=409, detail=detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update status: {str(e)}")


@router.get("/reviews/{review_id}/adaptation-candidates")
async def list_adaptation_candidates_by_review(
    review_id: str, status: Optional[str] = None, db=Depends(get_db_connection)
):
    """
    List adaptation candidates for a specific review.

    Args:
        review_id: Daily review UUID
        status: Optional status filter (pending, accepted, dismissed)

    Returns:
        List of adaptation candidates with applied metadata
    """
    try:
        from opti.domains.suggestions.models import SuggestionStatus

        suggestions_repo = SuggestionsRepository(db)
        review = await suggestions_repo.get_daily_review_by_id(review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Daily review not found")

        status_filter = None
        if status:
            try:
                status_filter = SuggestionStatus(status)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid status value")

        candidates = await suggestions_repo.list_adaptation_candidates(
            review_id, status=status_filter
        )

        return [
            {
                "id": c.id,
                "candidate_kind": c.candidate_kind.value,
                "target_ref": c.target_ref,
                "proposed_change": c.proposed_change,
                "reason_summary": c.reason_summary,
                "status": c.status.value,
                "can_accept": c.can_accept,
                "acceptance": _adaptation_acceptance_detail(c),
                "action_spec": c.action_spec.model_dump() if c.action_spec else None,
                "applied_entity_type": c.applied_entity_type,
                "applied_entity_id": c.applied_entity_id,
                "applied_result": c.applied_result.model_dump() if c.applied_result else None,
                "applied_at": c.applied_at.isoformat() if c.applied_at else None,
                "created_at": c.created_at.isoformat(),
            }
            for c in candidates
        ]

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to list adaptation candidates: {str(e)}"
        )


@router.get("/reviews/{review_id}/task-candidates")
async def list_task_candidates_by_review(
    review_id: str, status: Optional[str] = None, db=Depends(get_db_connection)
):
    """
    List task candidates for a specific review.

    Args:
        review_id: Daily review UUID
        status: Optional status filter (pending, accepted, dismissed)

    Returns:
        List of task candidates
    """
    try:
        from opti.domains.suggestions.models import SuggestionStatus

        suggestions_repo = SuggestionsRepository(db)
        review = await suggestions_repo.get_daily_review_by_id(review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Daily review not found")

        status_filter = None
        if status:
            try:
                status_filter = SuggestionStatus(status)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid status value")

        candidates = await suggestions_repo.list_task_candidates(review_id, status=status_filter)

        return await _serialize_task_candidates(candidates, db=db)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list task candidates: {str(e)}")


@router.post("/task-candidate-groups/{group_id}/accept")
async def accept_task_candidate_group(
    group_id: str,
    materialization_option: Optional[str] = None,
    attach_to_task_id: Optional[str] = None,
    db=Depends(get_db_connection),
):
    """
    Accept all currently pending candidates in a displayed group.

    Stage 13 Phase 5 MVP semantics:
    - creates N independent tasks (no parent/subtask)
    - applies shared batch-{date} tag
    - returns candidate-level success/failure mapping
    - 200 if all succeeded, 207 if partial, 404 if group has no pending members
    """
    try:
        from opti.domains.suggestions.models import MaterializationOption

        suggestions_repo = SuggestionsRepository(db)
        task_service = TaskService(TaskRepository(db))
        from opti.core.llm_service import LLMService
        from opti.domains.suggestions.enrichment import TaskEnrichmentService

        llm_service = LLMService()
        enrichment_service = TaskEnrichmentService(llm_service)
        materialization_service = TaskCandidateService(
            suggestions_repository=suggestions_repo,
            task_service=task_service,
            enrichment_service=enrichment_service,
            calendar_repository=CalendarRepository(db),
        )

        parsed_materialization_option = None
        if materialization_option is not None:
            try:
                parsed_materialization_option = MaterializationOption(materialization_option)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid materialization_option value")

        if (
            parsed_materialization_option == MaterializationOption.ATTACH_TO_TASK
            and not attach_to_task_id
        ):
            raise HTTPException(
                status_code=400,
                detail="attach_to_task_id is required for attach_to_task materialization",
            )

        result = await materialization_service.accept_group_and_materialize(
            group_id=group_id,
            materialization_option=parsed_materialization_option,
            attach_to_task_id=attach_to_task_id,
        )

        response_payload = {
            "message": "Group acceptance completed",
            "group_id": result.group_id,
            "accepted_count": result.accepted_count,
            "failed_count": result.failed_count,
            "accepted": [
                {"candidate_id": item.candidate_id, "task_id": item.task_id}
                for item in result.accepted
            ],
            "failures": [
                {"candidate_id": item.candidate_id, "reason": item.reason}
                for item in result.failures
            ],
            "shared_batch_tag": result.shared_batch_tag,
            "duplicate_warnings": result.duplicate_warnings,
        }

        if result.failed_count > 0:
            return JSONResponse(status_code=207, content=response_payload)

        return response_payload

    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Group acceptance failed: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to accept group: {str(e)}")
