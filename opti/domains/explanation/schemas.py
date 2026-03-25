"""Explanation domain schemas (data shapes only)."""

from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from opti.domains.explanation.models import PrimaryBottleneck


class DayExecutionExplanationRequest(BaseModel):
    """Request schema for explaining a day's execution."""
    day_key: str = Field(
        ...,
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        description="The day to explain, in YYYY-MM-DD format.",
        examples=["2026-03-25"]
    )


class DayExecutionExplanationResponse(BaseModel):
    """Response schema for a day's execution explanation."""
    day_key: str
    summary_text: str
    primary_bottleneck: PrimaryBottleneck
    contributing_factors: List[str]
    adaptation_suggestions: List[str]
    evidence_refs: List[str]

    class Config:
        orm_mode = True
        

class ReplanExplanationRequest(BaseModel):
    """Request schema for explaining a replan."""
    plan_before: dict
    plan_after: dict


class ReplanExplanationResponse(BaseModel):
    """Response schema for a replan explanation."""
    summary_text: str
    primary_reason: str
    evidence_refs: List[str]

    class Config:
        orm_mode = True
