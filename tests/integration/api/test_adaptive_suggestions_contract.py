"""Integration tests for adaptive suggestions API contract."""

from uuid import uuid4

import pytest
from httpx import AsyncClient

from opti.core.db import get_db
from opti.domains.suggestions.models import (
    AdaptationActionSpec,
    AdaptationActionType,
    AdaptationCandidate,
    AppliedAdaptationResult,
    BottleneckType,
    CandidateKind,
    DailyReview,
    SuggestionStatus,
    TaskCandidate,
    TaskPriority,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.repository import TaskRepository


async def _seed_review_with_candidates(async_client: AsyncClient) -> tuple[str, str, str]:
    del async_client
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    review = DailyReview(
        id=review_id,
        date="2026-03-25",
        summary_text="День перегружен и требует адаптаций.",
        primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
        contributing_factors=[BottleneckType.FOCUS_FRAGMENTATION],
        evidence_refs=["task:t1"],
    )
    await repository.create_daily_review(review)

    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=str(uuid4()),
            review_id=review_id,
            candidate_kind=CandidateKind.REDUCE_SCOPE,
            target_ref="task:t1",
            proposed_change="Сократить объём задачи",
            reason_summary="Слишком много обязательств на день",
            status=SuggestionStatus.PENDING,
        )
    )
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=str(uuid4()),
            review_id=review_id,
            candidate_kind=CandidateKind.SCHEDULE_BUFFER,
            target_ref=None,
            proposed_change="Добавить буферный слот",
            reason_summary="Нужен запас под переключения",
            status=SuggestionStatus.ACCEPTED,
            action_spec=AdaptationActionSpec(
                action_type=AdaptationActionType.CREATE_CALENDAR_SLOT,
                payload={
                    "title": "Буферный слот",
                    "description": "Резерв времени",
                    "start_time": "2026-03-26T14:00:00",
                    "end_time": "2026-03-26T15:00:00",
                    "location": None,
                    "all_day": False,
                },
            ),
            applied_entity_type="calendar_slot",
            applied_entity_id="slot-123",
            applied_result=AppliedAdaptationResult(
                entity_type="calendar_slot",
                entity_id="slot-123",
                payload={
                    "id": "slot-123",
                    "title": "Буферный слот",
                },
            ),
            applied_at=review.created_at,
        )
    )

    pending_task_candidate_id = str(uuid4())
    dismissed_task_candidate_id = str(uuid4())

    await repository.create_task_candidate(
        TaskCandidate(
            id=pending_task_candidate_id,
            review_id=review_id,
            text="Подготовить облегчённую версию отчёта",
            priority=TaskPriority.HIGH,
            reason_summary="Нужен реалистичный следующий шаг",
            status=SuggestionStatus.PENDING,
            estimated_duration_minutes=75,
        )
    )
    await repository.create_task_candidate(
        TaskCandidate(
            id=dismissed_task_candidate_id,
            review_id=review_id,
            text="Перенести несрочные задачи",
            priority=TaskPriority.MEDIUM,
            reason_summary="Чтобы снизить перегрузку",
            status=SuggestionStatus.DISMISSED,
        )
    )

    return review_id, pending_task_candidate_id, dismissed_task_candidate_id


@pytest.mark.asyncio
async def test_list_adaptation_candidates_by_review(async_client: AsyncClient):
    """The review-scoped adaptation candidates endpoint should return all candidates."""
    review_id, _, _ = await _seed_review_with_candidates(async_client)

    response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/adaptation-candidates"
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert {item["candidate_kind"] for item in data} == {"reduce_scope", "schedule_buffer"}
    assert all("action_spec" in item for item in data)
    assert all("can_accept" in item for item in data)
    assert all("applied_entity_type" in item for item in data)
    assert all("applied_entity_id" in item for item in data)
    assert all("applied_result" in item for item in data)
    assert all("applied_at" in item for item in data)
    
    # Verify can_accept logic
    reduce_scope = [item for item in data if item["candidate_kind"] == "reduce_scope"][0]
    schedule_buffer = [item for item in data if item["candidate_kind"] == "schedule_buffer"][0]
    assert reduce_scope["can_accept"] is True  # reduce_scope now materializes via LLM
    assert schedule_buffer["can_accept"] is False  # already accepted


@pytest.mark.asyncio
async def test_list_adaptation_candidates_by_review_filters_status(async_client: AsyncClient):
    """The review-scoped adaptation endpoint should support status filtering."""
    review_id, _, _ = await _seed_review_with_candidates(async_client)

    response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/adaptation-candidates?status=pending"
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["status"] == "pending"
    assert data[0]["candidate_kind"] == "reduce_scope"


@pytest.mark.asyncio
async def test_list_task_candidates_by_review(async_client: AsyncClient):
    """The review-scoped task candidates endpoint should return all task candidates."""
    review_id, _, _ = await _seed_review_with_candidates(async_client)

    response = await async_client.get(f"/api/v1/suggestions/reviews/{review_id}/task-candidates")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert {item["status"] for item in data} == {"pending", "dismissed"}
    assert all("materialized_task_id" in item for item in data)
    assert all("estimated_duration_minutes" in item for item in data)
    pending_candidate = next(item for item in data if item["status"] == "pending")
    assert pending_candidate["estimated_duration_minutes"] == 75


@pytest.mark.asyncio
async def test_list_task_candidates_by_review_filters_status(async_client: AsyncClient):
    """The review-scoped task endpoint should support status filtering."""
    review_id, _, _ = await _seed_review_with_candidates(async_client)

    response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/task-candidates?status=pending"
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["status"] == "pending"
    assert data[0]["priority"] == "high"
    assert data[0]["materialized_task_id"] is None
    assert data[0]["estimated_duration_minutes"] == 75


@pytest.mark.asyncio
async def test_accepting_task_candidate_materializes_real_task(async_client: AsyncClient):
    """Accepting a task candidate should create a real task and persist the linkage."""
    review_id, pending_candidate_id, _ = await _seed_review_with_candidates(async_client)
    del review_id

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{pending_candidate_id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["task_created"] is True
    assert data["candidate"]["id"] == pending_candidate_id
    assert data["candidate"]["status"] == "accepted"
    assert data["candidate"]["materialized_task_id"] == data["task_id"]

    task_repository = TaskRepository(get_db().get_connection())
    task = await task_repository.get_task_by_id(data["task_id"])
    assert task.title == "Подготовить облегчённую версию отчёта"
    assert task.description == "Нужен реалистичный следующий шаг"
    assert task.priority.value == "high"
    assert task.estimated_duration_minutes == 75

    suggestions_repository = SuggestionsRepository(get_db().get_connection())
    candidate = await suggestions_repository.get_task_candidate_by_id(pending_candidate_id)
    assert candidate is not None
    assert candidate.status == SuggestionStatus.ACCEPTED
    assert candidate.materialized_task_id == task.id


@pytest.mark.asyncio
async def test_accepting_task_candidate_is_idempotent(async_client: AsyncClient):
    """Re-accepting an already materialized candidate should not create a duplicate task."""
    _, pending_candidate_id, _ = await _seed_review_with_candidates(async_client)

    first_response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{pending_candidate_id}/status?status=accepted"
    )
    second_response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{pending_candidate_id}/status?status=accepted"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["task_created"] is True
    assert second_data["task_created"] is False
    assert second_data["task_id"] == first_data["task_id"]
    assert second_data["candidate"]["materialized_task_id"] == first_data["task_id"]


@pytest.mark.asyncio
async def test_dismissed_task_candidate_cannot_be_accepted(async_client: AsyncClient):
    """Dismissed task candidates should not silently materialize on acceptance attempts."""
    _, _, dismissed_candidate_id = await _seed_review_with_candidates(async_client)

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{dismissed_candidate_id}/status?status=accepted"
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Dismissed task candidate cannot be accepted"


@pytest.mark.asyncio
async def test_review_scoped_candidate_endpoints_return_404_for_missing_review(async_client: AsyncClient):
    """Review-scoped candidate endpoints should fail clearly when review does not exist."""
    missing_review_id = str(uuid4())

    adaptation_response = await async_client.get(
        f"/api/v1/suggestions/reviews/{missing_review_id}/adaptation-candidates"
    )
    task_response = await async_client.get(
        f"/api/v1/suggestions/reviews/{missing_review_id}/task-candidates"
    )

    assert adaptation_response.status_code == 404
    assert task_response.status_code == 404


@pytest.mark.asyncio
async def test_review_scoped_candidate_endpoints_validate_status(async_client: AsyncClient):
    """Review-scoped candidate endpoints should reject invalid status filters."""
    review_id, _, _ = await _seed_review_with_candidates(async_client)

    adaptation_response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/adaptation-candidates?status=wrong"
    )
    task_response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/task-candidates?status=wrong"
    )

    assert adaptation_response.status_code == 400
    assert task_response.status_code == 400
