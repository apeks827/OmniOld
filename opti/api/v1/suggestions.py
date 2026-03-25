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
from opti.core.errors import NotFoundError, ConflictError
from opti.core.llm_service import LLMService

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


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
        
        # Generate suggestions
        payload = await service.generate_for_review(date, language)
        
        return {
            "execution_explanation": {
                "summary_text": payload.execution_explanation.summary_text,
                "primary_bottleneck": payload.execution_explanation.primary_bottleneck.value,
                "contributing_factors": [f.value for f in payload.execution_explanation.contributing_factors],
                "evidence_refs": payload.execution_explanation.evidence_refs
            },
            "adaptation_candidates": payload.adaptation_candidates,
            "task_candidates": payload.task_candidates
        }
        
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
                "created_at": review.created_at.isoformat()
            },
            "adaptation_candidates": [
                {
                    "id": c.id,
                    "candidate_kind": c.candidate_kind.value,
                    "target_ref": c.target_ref,
                    "proposed_change": c.proposed_change,
                    "reason_summary": c.reason_summary,
                    "status": c.status.value,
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
            calendar_service = CalendarService(CalendarRepository(db))
            materialization_service = AdaptationCandidateService(
                suggestions_repository=suggestions_repo,
                calendar_service=calendar_service,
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
                "created_at": tc.created_at.isoformat()
            }
            for tc in candidates
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list task candidates: {str(e)}")
