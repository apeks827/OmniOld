"""Focused QA verification for Stage 12 Phase 3 accept-time placement recommendation."""

from __future__ import annotations

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient

from opti.domains.suggestions.models import (
    BottleneckType,
    DailyReview,
    SuggestionStatus,
    TaskCandidate,
    TaskPriority as SuggestionTaskPriority,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService


async def _seed_review(repository: SuggestionsRepository) -> DailyReview:
    return await repository.create_daily_review(
        DailyReview(
            id=str(uuid4()),
            date="2026-03-28",
            summary_text="Stage 12 Phase 3 verification",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )


async def _seed_candidate(
    repository: SuggestionsRepository,
    review_id: str,
    text: str,
    *,
    estimated_duration_minutes: int | None = None,
    tags: list[str] | None = None,
) -> TaskCandidate:
    return await repository.create_task_candidate(
        TaskCandidate(
            id=str(uuid4()),
            review_id=review_id,
            text=text,
            priority=SuggestionTaskPriority.MEDIUM,
            reason_summary="Stage 12 Phase 3 test candidate",
            status=SuggestionStatus.PENDING,
            estimated_duration_minutes=estimated_duration_minutes,
            tags=tags,
        )
    )


@pytest.mark.asyncio
async def test_accept_returns_placement_recommendation_in_api_response(
    async_client: AsyncClient,
    initialized_db,
):
    """Accept returns placement_json in API response when duration is present."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Review quarterly budget",
        estimated_duration_minutes=45,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["task_created"] is True
    assert data["candidate"]["status"] == "accepted"
    
    placement = data["candidate"]["placement_json"]
    assert placement is not None
    assert "recommended_start_time" in placement
    assert "confidence" in placement
    assert "reason" in placement


@pytest.mark.asyncio
async def test_placement_json_has_required_fields(
    async_client: AsyncClient,
    initialized_db,
):
    """placement_json contains required fields: recommended_start_time, confidence, reason."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Prepare presentation slides",
        estimated_duration_minutes=60,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    placement = data["candidate"]["placement_json"]
    
    assert placement is not None
    assert "recommended_start_time" in placement
    assert "confidence" in placement
    assert "reason" in placement
    
    # Validate field types and constraints
    assert isinstance(placement["recommended_start_time"], str)
    assert placement["confidence"] in ("high", "medium", "low")
    assert isinstance(placement["reason"], str)
    assert len(placement["reason"]) <= 200


@pytest.mark.asyncio
async def test_placement_json_persisted_to_task_candidates_table(
    async_client: AsyncClient,
    initialized_db,
):
    """placement_json is persisted to task_candidates table after accept."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Write documentation",
        estimated_duration_minutes=90,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    
    # Verify persistence by fetching from repository
    persisted = await suggestions_repo.get_task_candidate_by_id(candidate.id)
    assert persisted is not None
    assert persisted.placement_json is not None
    assert "recommended_start_time" in persisted.placement_json
    assert "confidence" in persisted.placement_json
    assert "reason" in persisted.placement_json


@pytest.mark.asyncio
async def test_placement_computation_is_fail_open_does_not_break_accept(
    async_client: AsyncClient,
    initialized_db,
):
    """Placement computation errors do not break accept/materialize flow (fail-open)."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    # Edge case: very large duration that might cause placement logic issues
    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Multi-day project",
        estimated_duration_minutes=10000,  # ~7 days
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    # Accept should succeed even if placement fails
    assert response.status_code == 200
    data = response.json()
    assert data["task_created"] is True
    assert data["task_id"]
    assert data["candidate"]["status"] == "accepted"
    
    # placement_json may be None if computation failed
    # This is acceptable fail-open behavior


@pytest.mark.asyncio
async def test_placement_uses_calendar_context_free_windows(
    async_client: AsyncClient,
    initialized_db,
):
    """Placement computation uses calendar context to find free windows."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    calendar_repo = CalendarRepository(connection)
    review = await _seed_review(suggestions_repo)

    # Create calendar slots to establish busy periods
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Morning meeting: 09:00-10:00
    await calendar_repo.create_slot(
        title="Morning standup",
        start_time=today.replace(hour=9, minute=0),
        end_time=today.replace(hour=10, minute=0),
    )
    
    # Lunch: 12:00-13:00
    await calendar_repo.create_slot(
        title="Lunch break",
        start_time=today.replace(hour=12, minute=0),
        end_time=today.replace(hour=13, minute=0),
    )

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Code review session",
        estimated_duration_minutes=30,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    placement = data["candidate"]["placement_json"]
    
    if placement is not None:
        # Verify placement is not during busy periods
        recommended_time = datetime.fromisoformat(placement["recommended_start_time"].replace("Z", "+00:00"))
        
        # Should not overlap with morning meeting (09:00-10:00)
        morning_start = today.replace(hour=9, minute=0, tzinfo=recommended_time.tzinfo)
        morning_end = today.replace(hour=10, minute=0, tzinfo=recommended_time.tzinfo)
        
        # Should not overlap with lunch (12:00-13:00)
        lunch_start = today.replace(hour=12, minute=0, tzinfo=recommended_time.tzinfo)
        lunch_end = today.replace(hour=13, minute=0, tzinfo=recommended_time.tzinfo)
        
        # Verify recommended time is outside busy periods
        assert not (morning_start <= recommended_time < morning_end), "Placement should not be during morning meeting"
        assert not (lunch_start <= recommended_time < lunch_end), "Placement should not be during lunch"


@pytest.mark.asyncio
async def test_placement_respects_task_duration(
    async_client: AsyncClient,
    initialized_db,
):
    """Placement computation respects task duration when finding free windows."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    calendar_repo = CalendarRepository(connection)
    review = await _seed_review(suggestions_repo)

    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Create a 30-minute gap: 10:00-10:30
    await calendar_repo.create_slot(
        title="Meeting A",
        start_time=today.replace(hour=9, minute=0),
        end_time=today.replace(hour=10, minute=0),
    )
    await calendar_repo.create_slot(
        title="Meeting B",
        start_time=today.replace(hour=10, minute=30),
        end_time=today.replace(hour=11, minute=30),
    )

    # Task requires 60 minutes, should not fit in 30-minute gap
    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Deep work session",
        estimated_duration_minutes=60,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    placement = data["candidate"]["placement_json"]
    
    if placement is not None:
        recommended_time = datetime.fromisoformat(placement["recommended_start_time"].replace("Z", "+00:00"))
        
        # Should not be placed in the 30-minute gap (10:00-10:30)
        gap_start = today.replace(hour=10, minute=0, tzinfo=recommended_time.tzinfo)
        gap_end = today.replace(hour=10, minute=30, tzinfo=recommended_time.tzinfo)
        
        assert not (gap_start <= recommended_time < gap_end), "60-minute task should not fit in 30-minute gap"


@pytest.mark.asyncio
async def test_placement_handles_temporal_hints_from_title(
    async_client: AsyncClient,
    initialized_db,
):
    """Placement computation parses temporal hints from task title."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    calendar_repo = CalendarRepository(connection)
    review = await _seed_review(suggestions_repo)

    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Create a call event at 14:00
    await calendar_repo.create_slot(
        title="Client call",
        start_time=today.replace(hour=14, minute=0),
        end_time=today.replace(hour=15, minute=0),
    )

    # Task with temporal hint "after call"
    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Follow up after call with notes",
        estimated_duration_minutes=30,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    placement = data["candidate"]["placement_json"]
    
    if placement is not None:
        # Should have context_hint indicating temporal parsing
        assert "context_hint" in placement
        
        # Recommended time should be after the call (after 15:00)
        recommended_time = datetime.fromisoformat(placement["recommended_start_time"].replace("Z", "+00:00"))
        call_end = today.replace(hour=15, minute=0, tzinfo=recommended_time.tzinfo)
        
        # Allow some flexibility, but should be reasonably close to after the call
        assert recommended_time >= call_end, "Task with 'after call' hint should be placed after the call"


@pytest.mark.asyncio
async def test_placement_handles_late_day_insufficient_time_cases(
    async_client: AsyncClient,
    initialized_db,
):
    """Placement uses the remaining free part of the day and only falls back to low confidence when truly insufficient."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    calendar_repo = CalendarRepository(connection)
    review = await _seed_review(suggestions_repo)

    now = datetime.now().replace(second=0, microsecond=0)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Keep the day busy up to the evening, but leave a valid same-day window later.
    for hour in range(9, 18):
        await calendar_repo.create_slot(
            title=f"Meeting {hour}",
            start_time=today.replace(hour=hour, minute=0),
            end_time=today.replace(hour=hour, minute=50),
        )

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Important task",
        estimated_duration_minutes=60,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    placement = data["candidate"]["placement_json"]

    assert placement is not None
    assert placement["confidence"] == "medium"
    assert placement["reason"] == "First available free window"

    recommended_time = datetime.fromisoformat(
        placement["recommended_start_time"].replace("Z", "+00:00")
    )
    # Meetings fill 9:00-17:50, so first free window starts at 17:50
    assert recommended_time >= today.replace(hour=17, minute=50, tzinfo=recommended_time.tzinfo)


@pytest.mark.asyncio
async def test_placement_computed_after_duration_enrichment_when_missing_on_candidate(
    async_client: AsyncClient,
    initialized_db,
):
    """Accept-time enrichment fills missing duration, so placement can still be computed."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Task without duration",
        estimated_duration_minutes=None,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()

    placement = data["candidate"]["placement_json"]
    assert placement is not None
    assert placement["confidence"] in ("medium", "low", "high")
    assert "recommended_start_time" in placement

    persisted = await suggestions_repo.get_task_candidate_by_id(candidate.id)
    assert persisted is not None
    assert persisted.estimated_duration_minutes == 60
    assert persisted.placement_json is not None
    assert persisted.placement_json["recommended_start_time"] == placement["recommended_start_time"]


@pytest.mark.asyncio
async def test_overlap_window_started_earlier_but_still_open_now_is_recommended_and_persisted(
    async_client: AsyncClient,
    initialized_db,
):
    """Regression: overlapping same-day free window is valid, clamped to now, and persists via repository readback."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    calendar_repo = CalendarRepository(connection)
    review = await _seed_review(suggestions_repo)

    now = datetime.now().replace(second=0, microsecond=0)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Busy early morning, then a free window that started earlier and remains open now,
    # then another event later to bound the window.
    window_start = now - timedelta(minutes=30)
    window_end = now + timedelta(minutes=90)

    await calendar_repo.create_slot(
        title="Morning block",
        start_time=today.replace(hour=9, minute=0),
        end_time=window_start,
    )
    await calendar_repo.create_slot(
        title="Next event",
        start_time=window_end,
        end_time=window_end + timedelta(minutes=30),
    )

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Ordinary accept flow task",
        estimated_duration_minutes=45,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    placement = data["candidate"]["placement_json"]

    assert placement is not None
    recommended_time = datetime.fromisoformat(
        placement["recommended_start_time"].replace("Z", "+00:00")
    )
    now_with_tz = now.replace(tzinfo=recommended_time.tzinfo)
    window_start_with_tz = window_start.replace(tzinfo=recommended_time.tzinfo)
    window_end_with_tz = window_end.replace(tzinfo=recommended_time.tzinfo)

    assert recommended_time >= now_with_tz
    assert recommended_time < window_end_with_tz
    assert placement["free_window"]["start"].startswith(window_start.isoformat())

    persisted = await suggestions_repo.get_task_candidate_by_id(candidate.id)
    assert persisted is not None
    assert persisted.placement_json is not None
    assert persisted.placement_json["recommended_start_time"] == placement["recommended_start_time"]
    assert persisted.placement_json["free_window"]["end"] == placement["free_window"]["end"]
    listed = await suggestions_repo.list_task_candidates(review.id)
    persisted_from_list = next(tc for tc in listed if tc.id == candidate.id)
    assert persisted_from_list.placement_json is not None
    assert persisted_from_list.placement_json["recommended_start_time"] == placement["recommended_start_time"]
    assert window_start_with_tz <= recommended_time < window_end_with_tz


@pytest.mark.asyncio
async def test_placement_skipped_when_service_receives_no_duration_directly():
    """PlacementService itself still fail-opens when called without a valid duration."""
    from opti.domains.suggestions.placement import PlacementService

    service = PlacementService()
    result = await service.recommend_placement(
        task_title="Task without duration",
        estimated_duration_minutes=None,
        tags=None,
        target_date=datetime.now().date(),
        calendar_slots=[],
        current_time=datetime.now(),
    )

    assert result is None


@pytest.mark.asyncio
async def test_placement_skipped_when_no_duration(
    async_client: AsyncClient,
    initialized_db,
):
    """Backward-compat alias for the direct service-level no-duration contract."""
    from opti.domains.suggestions.placement import PlacementService

    service = PlacementService()
    result = await service.recommend_placement(
        task_title="Task without duration",
        estimated_duration_minutes=None,
        tags=None,
        target_date=datetime.now().date(),
        calendar_slots=[],
        current_time=datetime.now(),
    )

    assert result is None


@pytest.mark.asyncio
async def test_placement_recommendation_only_no_automatic_slot_creation(
    async_client: AsyncClient,
    initialized_db,
):
    """Placement is recommendation-only; no automatic calendar slot creation."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    calendar_repo = CalendarRepository(connection)
    review = await _seed_review(suggestions_repo)

    # Count calendar slots before accept
    slots_before = await calendar_repo.list_slots()
    count_before = len(slots_before)

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Task with placement",
        estimated_duration_minutes=45,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["candidate"]["placement_json"] is not None

    # Count calendar slots after accept
    slots_after = await calendar_repo.list_slots()
    count_after = len(slots_after)

    # No new calendar slots should be created automatically
    assert count_after == count_before, "Placement should not auto-create calendar slots"


@pytest.mark.asyncio
async def test_placement_targets_today_calendar_context_only(
    async_client: AsyncClient,
    initialized_db,
):
    """Placement computation targets today's calendar context only (Phase 3 scope)."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    calendar_repo = CalendarRepository(connection)
    review = await _seed_review(suggestions_repo)

    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = today + timedelta(days=1)
    
    # Create slots for tomorrow (should be ignored)
    await calendar_repo.create_slot(
        title="Tomorrow meeting",
        start_time=tomorrow.replace(hour=10, minute=0),
        end_time=tomorrow.replace(hour=11, minute=0),
    )

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Task for today",
        estimated_duration_minutes=30,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    placement = data["candidate"]["placement_json"]
    
    if placement is not None:
        recommended_time = datetime.fromisoformat(placement["recommended_start_time"].replace("Z", "+00:00"))
        
        # Recommended time should be today, not tomorrow
        assert recommended_time.date() == today.date(), "Placement should target today only"


@pytest.mark.asyncio
async def test_idempotent_accept_preserves_placement_json(
    async_client: AsyncClient,
    initialized_db,
):
    """Idempotent accept preserves placement_json from first accept."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Idempotent test",
        estimated_duration_minutes=45,
    )

    # First accept
    first_response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )
    assert first_response.status_code == 200
    first_data = first_response.json()
    first_placement = first_data["candidate"]["placement_json"]

    # Second accept (idempotent)
    second_response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )
    assert second_response.status_code == 200
    second_data = second_response.json()
    second_placement = second_data["candidate"]["placement_json"]

    # placement_json should be preserved
    assert first_placement == second_placement


@pytest.mark.asyncio
async def test_accept_skips_overlapping_now_window_when_remaining_tail_is_too_short(
    async_client: AsyncClient,
    initialized_db,
):
    """Regression: accept flow must not recommend a now-clamped start if the remaining window tail is shorter than task duration."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    calendar_repo = CalendarRepository(connection)
    review = await _seed_review(suggestions_repo)

    now = datetime.now().replace(second=0, microsecond=0)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    window_end = now + timedelta(minutes=20)
    later_window_start = now + timedelta(minutes=50)

    await calendar_repo.create_slot(
        title="Morning block",
        start_time=today.replace(hour=9, minute=0),
        end_time=now - timedelta(minutes=30),
    )
    await calendar_repo.create_slot(
        title="Soon event",
        start_time=window_end,
        end_time=later_window_start,
    )

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Task that needs a real slot",
        estimated_duration_minutes=30,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    placement = data["candidate"]["placement_json"]

    assert placement is not None
    recommended_time = datetime.fromisoformat(
        placement["recommended_start_time"].replace("Z", "+00:00")
    )
    recommended_time_naive = recommended_time.replace(tzinfo=None)

    assert recommended_time_naive >= later_window_start
    assert recommended_time_naive >= now + timedelta(minutes=30)


@pytest.mark.asyncio
async def test_accept_temporal_hint_does_not_persist_impossible_start_inside_window(
    async_client: AsyncClient,
    initialized_db,
):
    """Regression: accept flow must not persist a temporal-hint recommendation when the hinted start lacks enough remaining time before the next busy slot."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    calendar_repo = CalendarRepository(connection)
    review = await _seed_review(suggestions_repo)

    now = datetime.now().replace(second=0, microsecond=0)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    call_start = today.replace(hour=max(10, now.hour + 1), minute=0)
    call_end = call_start + timedelta(minutes=30)
    hinted_start = call_end + timedelta(minutes=15)
    next_event_start = hinted_start + timedelta(minutes=15)

    await calendar_repo.create_slot(
        title="Client call",
        start_time=call_start,
        end_time=call_end,
    )
    await calendar_repo.create_slot(
        title="Next meeting",
        start_time=next_event_start,
        end_time=next_event_start + timedelta(minutes=30),
    )

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Follow up after call",
        estimated_duration_minutes=30,
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    placement = data["candidate"]["placement_json"]

    if placement is not None:
        recommended_time = datetime.fromisoformat(
            placement["recommended_start_time"].replace("Z", "+00:00")
        )
        assert recommended_time.replace(tzinfo=None) != hinted_start
