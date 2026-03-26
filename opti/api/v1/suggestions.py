"""API router for adaptive suggestions (Phase 7)."""

from fastapi import APIRouter, Depends, HTTPException
from typing import Optional

from opti.core.db import get_db_connection
from opti.domains.suggestions.service import PlanExplanationService
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.calendar.service import CalendarService
from opti.domains.suggestions.task_candidate_service import TaskCandidateService
from opti.domains.suggestions.adaptation_candidate_service import AdaptationCandidateService
from opti.domains.suggestions.models import CandidateKind, SuggestionStatus
from opti.core.errors import NotFoundError, ConflictError
from opti.core.llm_service import LLMService

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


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
        "applied_result": candidate.applied_result.model_dump() if candidate.applied_result else None,
        "applied_at": candidate.applied_at.isoformat() if candidate.applied_at else None,
        "created_at": candidate.created_at.isoformat()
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
        "created_at": candidate.created_at.isoformat()
    }


def _serialize_review(review):
    return {
        "id": review.id,
        "date": review.date,
        "summary_text": review.summary_text,
        "primary_bottleneck": review.primary_bottleneck.value,
        "contributing_factors": [f.value for f in review.contributing_factors],
        "evidence_refs": review.evidence_refs,
        "created_at": review.created_at.isoformat()
    }


def _serialize_execution_explanation(execution_explanation):
    return {
        "summary_text": execution_explanation.summary_text,
        "primary_bottleneck": execution_explanation.primary_bottleneck.value,
        "contributing_factors": [f.value for f in execution_explanation.contributing_factors],
        "evidence_refs": execution_explanation.evidence_refs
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
                "ru": "Эту адаптацию пока нельзя принять автоматически — для неё нет структурированного действия.",
                "en": "This adaptation cannot be accepted automatically yet because it has no structured action.",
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
            "message": detail["reason_text"]["en"] if detail["reason_text"] else "Adaptation candidate cannot be accepted",
            "message_ru": detail["reason_text"]["ru"] if detail["reason_text"] else None,
        }
    )


def _is_adaptation_candidate_materializable(candidate) -> bool:
    return candidate.can_accept


def _serialize_adaptation_candidate_response(candidate):
    return _serialize_adaptation_candidate_with_acceptance(candidate)


def _serialize_adaptation_candidates(candidates):
    return [_serialize_adaptation_candidate_response(candidate) for candidate in candidates]


def _serialize_task_candidates(candidates):
    return [_serialize_task_candidate(candidate) for candidate in candidates]


def _serialize_daily_review_payload(review, adaptation_candidates, task_candidates):
    return {
        "review": _serialize_review(review),
        "adaptation_candidates": _serialize_adaptation_candidates(adaptation_candidates),
        "task_candidates": _serialize_task_candidates(task_candidates),
    }


def _serialize_generate_review_payload(payload):
    return {
        "execution_explanation": _serialize_execution_explanation(payload.execution_explanation),
        "adaptation_candidates": payload.adaptation_candidates,
        "task_candidates": payload.task_candidates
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


def _serialize_materialized_task_result(result):
    return {
        "message": "Task candidate accepted and materialized successfully",
        "candidate": _serialize_task_candidate(result.candidate),
        "task_id": result.task_id,
        "task_created": result.task_created,
    }


def _fetch_adaptation_candidate_or_404(suggestions_repo, candidate_id: str):
    return suggestions_repo.get_adaptation_candidate_by_id(candidate_id)


def _fetch_task_candidate_or_404(suggestions_repo, candidate_id: str):
    return suggestions_repo.get_task_candidate_by_id(candidate_id)


def _serialize_review_candidates_only(candidates):
    return _serialize_adaptation_candidates(candidates)


def _serialize_review_task_candidates_only(candidates):
    return _serialize_task_candidates(candidates)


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
    return TaskCandidateService(
        suggestions_repository=suggestions_repo,
        task_service=_init_task_service(db),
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
        llm_service=llm_service
    )


def _detail_message(detail) -> str:
    if isinstance(detail, dict):
        return detail.get("message") or "Request failed"
    return str(detail)


def _serialize_generated_adaptation_candidates(candidates):
    """Serialize generated adaptation candidates from payload dicts to API response format."""
    from opti.domains.suggestions.models import AdaptationCandidate, CandidateKind, SuggestionStatus, AdaptationActionSpec
    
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
        "adaptation_candidates": _serialize_generated_adaptation_candidates(payload.adaptation_candidates),
        "task_candidates": _serialize_generated_task_candidates(payload.task_candidates),
    }


def _serialize_stored_review(review, adaptation_candidates, task_candidates):
    return _serialize_daily_review_payload(review, adaptation_candidates, task_candidates)



def _serialize_generated_payload_from_stored_review(review, adaptation_candidates, task_candidates):
    return {
        "execution_explanation": _serialize_execution_explanation(review),
        "adaptation_candidates": _serialize_adaptation_candidates(adaptation_candidates),
        "task_candidates": _serialize_task_candidates(task_candidates),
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


def _stored_review_payload(review, adaptation_candidates, task_candidates):
    return _serialize_stored_review(review, adaptation_candidates, task_candidates)


def _materialized_adaptation_payload(result):
    return _serialize_adaptation_candidate_accept_response(result)


def _materialized_task_payload(result):
    return _serialize_task_candidate_accept_response(result)


def _list_adaptation_payload(candidates):
    return _serialize_adaptation_candidates(candidates)


def _list_task_payload(candidates):
    return _serialize_task_candidates(candidates)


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
    return TaskCandidateService(
        suggestions_repository=suggestions_repo,
        task_service=TaskService(TaskRepository(db)),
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


def _serialize_review_candidates(review, adaptation_candidates, task_candidates):
    return _serialize_daily_review_payload(review, adaptation_candidates, task_candidates)


def _serialize_generate_response(payload):
    return _serialize_generated_payload(payload)


def _fetch_review_or_404(suggestions_repo, date: str):
    return suggestions_repo.get_daily_review_by_date(date)


@router.post("/daily-review/{date}")
async def generate_daily_review(
    date: str,
    language: Optional[str] = "ru",
    db=Depends(get_db_connection)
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
            llm_service=llm_service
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
        return _serialize_generated_payload_from_stored_review(
            review,
            adaptation_candidates,
            task_candidates,
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate suggestions: {str(e)}")


@router.get("/daily-review/{date}")
async def get_daily_review(
    date: str,
    db=Depends(get_db_connection)
):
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
        
        return {
            "review": {
                "id": review.id,
                "date": review.date,
                "summary_text": review.summary_text,
                "primary_bottleneck": review.primary_bottleneck.value,
                "contributing_factors": [f.value for f in review.contributing_factors],
                "evidence_refs": review.evidence_refs,
                "created_at": review.created_at.isoformat(),
                "last_suggestions_generated_at": review.last_suggestions_generated_at.isoformat() if review.last_suggestions_generated_at else None,
                "orchestration_run_id": review.orchestration_run_id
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
                    "created_at": c.created_at.isoformat()
                }
                for c in adaptation_candidates
            ],
            "task_candidates": [
                {
                    "id": tc.id,
                    "text": tc.text,
                    "priority": tc.priority.value,
                    "reason_summary": tc.reason_summary,
                    "status": tc.status.value,
                    "materialized_task_id": tc.materialized_task_id,
                    "estimated_duration_minutes": tc.estimated_duration_minutes,
                    "created_at": tc.created_at.isoformat()
                }
                for tc in task_candidates
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve review: {str(e)}")


@router.patch("/adaptation-candidates/{candidate_id}/status")
async def update_adaptation_status(
    candidate_id: str,
    status: str,
    db=Depends(get_db_connection)
):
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
                    "action_spec": result.candidate.action_spec.model_dump() if result.candidate.action_spec else None,
                    "applied_entity_type": result.candidate.applied_entity_type,
                    "applied_entity_id": result.candidate.applied_entity_id,
                    "applied_result": result.candidate.applied_result.model_dump() if result.candidate.applied_result else None,
                    "applied_at": result.candidate.applied_at.isoformat() if result.candidate.applied_at else None,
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
    db=Depends(get_db_connection)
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
            materialization_service = TaskCandidateService(
                suggestions_repository=suggestions_repo,
                task_service=task_service,
            )
            result = await materialization_service.accept_and_materialize(candidate_id)
            return {
                "message": "Task candidate accepted and materialized successfully",
                "candidate": {
                    "id": result.candidate.id,
                    "review_id": result.candidate.review_id,
                    "text": result.candidate.text,
                    "priority": result.candidate.priority.value,
                    "reason_summary": result.candidate.reason_summary,
                    "status": result.candidate.status.value,
                    "materialized_task_id": result.candidate.materialized_task_id,
                    "estimated_duration_minutes": result.candidate.estimated_duration_minutes,
                    "created_at": result.candidate.created_at.isoformat(),
                },
                "task_id": result.task_id,
                "task_created": result.task_created,
            }

        await suggestions_repo.update_task_candidate_status(candidate_id, desired_status)
        return {"message": "Status updated successfully"}

    except ValueError as e:
        detail = str(e)
        if detail == "Invalid status value":
            raise HTTPException(status_code=400, detail=detail)
        raise HTTPException(status_code=409, detail=detail)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update status: {str(e)}")


@router.get("/reviews/{review_id}/adaptation-candidates")
async def list_adaptation_candidates_by_review(
    review_id: str,
    status: Optional[str] = None,
    db=Depends(get_db_connection)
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

        candidates = await suggestions_repo.list_adaptation_candidates(review_id, status=status_filter)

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
                "created_at": c.created_at.isoformat()
            }
            for c in candidates
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list adaptation candidates: {str(e)}")


@router.get("/reviews/{review_id}/task-candidates")
async def list_task_candidates_by_review(
    review_id: str,
    status: Optional[str] = None,
    db=Depends(get_db_connection)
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

        return [
            {
                "id": tc.id,
                "text": tc.text,
                "priority": tc.priority.value,
                "reason_summary": tc.reason_summary,
                "status": tc.status.value,
                "materialized_task_id": tc.materialized_task_id,
                "estimated_duration_minutes": tc.estimated_duration_minutes,
                "created_at": tc.created_at.isoformat()
            }
            for tc in candidates
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list task candidates: {str(e)}")
