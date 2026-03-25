"""API endpoints for explanations."""

from fastapi import APIRouter, Depends, HTTPException

from opti.api.deps import get_explanation_service
from opti.domains.explanation.service import ExplanationService
from opti.domains.explanation.schemas import (
    DayExecutionExplanationRequest,
    DayExecutionExplanationResponse,
    ReplanExplanationRequest,
    ReplanExplanationResponse,
)
from opti.core.errors import ValidationError

router = APIRouter()


@router.post(
    "/day-execution",
    response_model=DayExecutionExplanationResponse,
    summary="Explain Day Execution",
    description="Analyzes a given day's execution and provides an explanation for any drift.",
    tags=["Explanation"],
)
async def explain_day_execution(
    request: DayExecutionExplanationRequest,
    service: ExplanationService = Depends(get_explanation_service),
):
    """
    API endpoint to generate an explanation for a day's execution.
    """
    try:
        explanation = await service.explain_day_execution(request.day_key)
        # Manually construct response from dataclass
        return DayExecutionExplanationResponse(
            day_key=explanation.day_key,
            summary_text=explanation.summary_text,
            primary_bottleneck=explanation.primary_bottleneck,
            contributing_factors=explanation.contributing_factors,
            adaptation_suggestions=explanation.adaptation_suggestions,
            evidence_refs=explanation.evidence_refs,
        )
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")


@router.post(
    "/replan",
    response_model=ReplanExplanationResponse,
    summary="Explain Replan",
    description="Analyzes the differences between two plans and explains the replan.",
    tags=["Explanation"],
)
async def explain_replan(
    request: ReplanExplanationRequest,
    service: ExplanationService = Depends(get_explanation_service),
):
    """
    API endpoint to generate an explanation for a replan.
    """
    try:
        explanation = await service.explain_replan(request.plan_before, request.plan_after)
        return ReplanExplanationResponse(
            summary_text=explanation.summary_text,
            primary_reason=explanation.primary_reason,
            evidence_refs=explanation.evidence_refs,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")
