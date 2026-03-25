"""Integration test for legacy schedule_buffer compatibility."""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient

from opti.core.db import get_db
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.suggestions.models import (
    AdaptationCandidate,
    BottleneckType,
    CandidateKind,
    DailyReview,
    SuggestionStatus,
)
from opti.domains.suggestions.repository import SuggestionsRepository


@pytest.mark.asyncio
async def test_legacy_schedule_buffer_without_action_spec_exposes_can_accept_true(async_client: AsyncClient):
    """Legacy schedule_buffer candidates without action_spec should still expose can_accept=True."""
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-25",
            summary_text="Legacy review",
            primary_bottleneck=BottleneckType.UNEXPECTED_MEETINGS,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    legacy_candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=legacy_candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.SCHEDULE_BUFFER,
            target_ref=None,
            proposed_change="Добавить буферный блок",
            reason_summary="Много прерываний",
            status=SuggestionStatus.PENDING,
            action_spec=None,  # Legacy: no structured action spec
        )
    )

    response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/adaptation-candidates"
    )

    assert response.status_code == 200
    candidates = response.json()
    assert len(candidates) == 1
    assert candidates[0]["can_accept"] is True
    assert candidates[0]["candidate_kind"] == "schedule_buffer"
    assert candidates[0]["action_spec"] is None


@pytest.mark.asyncio
async def test_accepting_legacy_schedule_buffer_without_action_spec_materializes_calendar_slot(async_client: AsyncClient):
    """Accepting a legacy schedule_buffer candidate without action_spec should create a calendar slot via fallback."""
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-25",
            summary_text="Legacy review",
            primary_bottleneck=BottleneckType.UNEXPECTED_MEETINGS,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    legacy_candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=legacy_candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.SCHEDULE_BUFFER,
            target_ref=None,
            proposed_change="Добавить буферный блок на завтра 14:00-15:00",
            reason_summary="Много прерываний",
            status=SuggestionStatus.PENDING,
            action_spec=None,  # Legacy: no structured action spec
        )
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{legacy_candidate_id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["mutation_applied"] is True
    assert data["applied_entity_type"] == "calendar_slot"
    assert data["applied_entity_id"] is not None
    assert data["candidate"]["status"] == "accepted"
    assert data["candidate"]["applied_entity_type"] == "calendar_slot"
    assert data["candidate"]["applied_entity_id"] == data["applied_entity_id"]
    assert data["candidate"]["applied_at"] is not None

    # Verify calendar slot was actually created
    calendar_repo = CalendarRepository(get_db().get_connection())
    slot = await calendar_repo.get_slot_by_id(data["applied_entity_id"])
    assert slot is not None
    assert slot.title is not None
    assert slot.start_time is not None
    assert slot.end_time is not None


@pytest.mark.asyncio
async def test_accepting_legacy_schedule_buffer_is_idempotent(async_client: AsyncClient):
    """Re-accepting a legacy schedule_buffer candidate should not create duplicate slots."""
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-25",
            summary_text="Legacy review",
            primary_bottleneck=BottleneckType.UNEXPECTED_MEETINGS,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    legacy_candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=legacy_candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.SCHEDULE_BUFFER,
            target_ref=None,
            proposed_change="Добавить буферный блок",
            reason_summary="Много прерываний",
            status=SuggestionStatus.PENDING,
            action_spec=None,  # Legacy: no structured action spec
        )
    )

    first_response = await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{legacy_candidate_id}/status?status=accepted"
    )
    second_response = await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{legacy_candidate_id}/status?status=accepted"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["mutation_applied"] is True
    assert second_data["mutation_applied"] is False
    assert second_data["applied_entity_id"] == first_data["applied_entity_id"]
    assert second_data["candidate"]["applied_entity_id"] == first_data["applied_entity_id"]
