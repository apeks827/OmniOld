"""Integration tests for Stage 4 adaptation candidate materialization."""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient

from opti.core.db import get_db
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.suggestions.models import (
    AdaptationActionSpec,
    AdaptationActionType,
    AdaptationCandidate,
    BottleneckType,
    CandidateKind,
    DailyReview,
    SuggestionStatus,
)
from opti.domains.suggestions.repository import SuggestionsRepository


async def _seed_review_with_adaptation_candidates(async_client: AsyncClient) -> tuple[str, str, str, str]:
    """Seed a review with adaptation candidates for testing materialization."""
    del async_client
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-26",
            summary_text="День перегружен прерываниями.",
            primary_bottleneck=BottleneckType.UNEXPECTED_MEETINGS,
            contributing_factors=[],
            evidence_refs=["metric:interruptions"],
        )
    )

    # Candidate with structured action spec (schedule_buffer -> create_calendar_slot)
    tomorrow = datetime.now() + timedelta(days=1)
    buffer_start = tomorrow.replace(hour=14, minute=0, second=0, microsecond=0)
    buffer_end = buffer_start + timedelta(hours=1)

    action_spec = AdaptationActionSpec(
        action_type=AdaptationActionType.CREATE_CALENDAR_SLOT,
        payload={
            "title": "Буферный блок",
            "description": "Время для обработки прерываний",
            "start_time": buffer_start.isoformat(),
            "end_time": buffer_end.isoformat(),
            "location": None,
            "all_day": False,
        },
    )

    supported_candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=supported_candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.SCHEDULE_BUFFER,
            target_ref=None,
            proposed_change="Запланировать буферный блок на завтра",
            reason_summary="Много прерываний",
            status=SuggestionStatus.PENDING,
            action_spec=action_spec,
        )
    )

    # Candidate without action spec (still unsupported)
    unsupported_candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=unsupported_candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.INCREASE_ENERGY,
            target_ref=None,
            proposed_change="Добавить восстановление энергии",
            reason_summary="Перегрузка",
            status=SuggestionStatus.PENDING,
            action_spec=None,
        )
    )

    # Dismissed candidate with action spec
    dismissed_candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=dismissed_candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.SCHEDULE_BUFFER,
            target_ref=None,
            proposed_change="Другой буферный блок",
            reason_summary="Тоже много прерываний",
            status=SuggestionStatus.DISMISSED,
            action_spec=action_spec,
        )
    )

    return review_id, supported_candidate_id, unsupported_candidate_id, dismissed_candidate_id


@pytest.mark.asyncio
async def test_accepting_adaptation_candidate_materializes_calendar_slot(async_client: AsyncClient):
    """Accepting a schedule_buffer candidate should create a real calendar slot."""
    _, supported_id, _, _ = await _seed_review_with_adaptation_candidates(async_client)

    response = await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{supported_id}/status?status=accepted"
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
    assert slot.title == "Буферный блок"
    assert slot.description == "Время для обработки прерываний"


@pytest.mark.asyncio
async def test_accepting_adaptation_candidate_is_idempotent(async_client: AsyncClient):
    """Re-accepting an already materialized candidate should not create duplicate slots."""
    _, supported_id, _, _ = await _seed_review_with_adaptation_candidates(async_client)

    first_response = await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{supported_id}/status?status=accepted"
    )
    second_response = await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{supported_id}/status?status=accepted"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["mutation_applied"] is True
    assert second_data["mutation_applied"] is False
    assert second_data["applied_entity_id"] == first_data["applied_entity_id"]
    assert second_data["candidate"]["applied_entity_id"] == first_data["applied_entity_id"]


@pytest.mark.asyncio
async def test_accepting_still_unsupported_adaptation_candidate_fails_clearly(async_client: AsyncClient):
    """Unsupported non-reduce_scope candidates without action specs should still fail clearly."""
    _, _, unsupported_id, _ = await _seed_review_with_adaptation_candidates(async_client)

    response = await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{unsupported_id}/status?status=accepted"
    )

    assert response.status_code == 409
    detail = response.json()["detail"]
    assert detail["code"] == "not_materializable"
    assert "cannot be accepted automatically" in detail["message"]
    assert "нельзя принять автоматически" in detail["message_ru"]


@pytest.mark.asyncio
async def test_dismissed_adaptation_candidate_cannot_be_accepted(async_client: AsyncClient):
    """Dismissed adaptation candidates should not materialize on acceptance attempts."""
    _, _, _, dismissed_id = await _seed_review_with_adaptation_candidates(async_client)

    response = await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{dismissed_id}/status?status=accepted"
    )

    assert response.status_code == 409
    assert "Dismissed adaptation candidate cannot be accepted" in response.json()["detail"]


@pytest.mark.asyncio
async def test_adaptation_candidate_list_exposes_applied_metadata(async_client: AsyncClient):
    """List and get endpoints should expose applied metadata for accepted candidates."""
    review_id, supported_id, _, _ = await _seed_review_with_adaptation_candidates(async_client)

    # Accept one candidate
    await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{supported_id}/status?status=accepted"
    )

    # List candidates
    list_response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/adaptation-candidates"
    )
    assert list_response.status_code == 200
    candidates = list_response.json()

    accepted = [c for c in candidates if c["id"] == supported_id][0]
    assert accepted["status"] == "accepted"
    assert accepted["applied_entity_type"] == "calendar_slot"
    assert accepted["applied_entity_id"] is not None
    assert accepted["applied_result"] is not None
    assert accepted["applied_at"] is not None
    assert accepted["action_spec"] is not None

    # Get review
    review_response = await async_client.get(f"/api/v1/suggestions/daily-review/2026-03-26")
    assert review_response.status_code == 200
    review_data = review_response.json()

    accepted_in_review = [
        c for c in review_data["adaptation_candidates"] if c["id"] == supported_id
    ][0]
    assert accepted_in_review["status"] == "accepted"
    assert accepted_in_review["can_accept"] is False
    assert accepted_in_review["applied_entity_type"] == "calendar_slot"
    assert accepted_in_review["applied_entity_id"] is not None


@pytest.mark.asyncio
async def test_adaptation_candidate_with_invalid_action_spec_fails_clearly(async_client: AsyncClient):
    """Candidates with malformed action specs should fail with clear conflict error."""
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-27",
            summary_text="Test",
            primary_bottleneck=BottleneckType.OVERESTIMATION,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    # Create candidate with invalid action spec (missing required fields)
    invalid_spec = AdaptationActionSpec(
        action_type=AdaptationActionType.CREATE_CALENDAR_SLOT,
        payload={"title": "Missing start/end times"},
    )

    invalid_candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=invalid_candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.SCHEDULE_BUFFER,
            target_ref=None,
            proposed_change="Invalid spec",
            reason_summary="Test",
            status=SuggestionStatus.PENDING,
            action_spec=invalid_spec,
        )
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{invalid_candidate_id}/status?status=accepted"
    )

    assert response.status_code == 409
    assert "invalid structured action spec" in response.json()["detail"]
