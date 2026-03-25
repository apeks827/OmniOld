"""Integration tests for adaptive suggestions API contract."""

from uuid import uuid4

import pytest
from httpx import AsyncClient

from opti.core.db import get_db
from opti.domains.suggestions.models import (
    AdaptationCandidate,
    BottleneckType,
    CandidateKind,
    DailyReview,
    SuggestionStatus,
    TaskCandidate,
    TaskPriority,
)
from opti.domains.suggestions.repository import SuggestionsRepository


async def _seed_review_with_candidates(async_client: AsyncClient) -> str:
    del async_client
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-25",
            summary_text="День перегружен и требует адаптаций.",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[BottleneckType.FOCUS_FRAGMENTATION],
            evidence_refs=["task:t1"],
        )
    )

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
        )
    )

    await repository.create_task_candidate(
        TaskCandidate(
            id=str(uuid4()),
            review_id=review_id,
            text="Подготовить облегчённую версию отчёта",
            priority=TaskPriority.HIGH,
            reason_summary="Нужен реалистичный следующий шаг",
            status=SuggestionStatus.PENDING,
        )
    )
    await repository.create_task_candidate(
        TaskCandidate(
            id=str(uuid4()),
            review_id=review_id,
            text="Перенести несрочные задачи",
            priority=TaskPriority.MEDIUM,
            reason_summary="Чтобы снизить перегрузку",
            status=SuggestionStatus.DISMISSED,
        )
    )

    return review_id


@pytest.mark.asyncio
async def test_list_adaptation_candidates_by_review(async_client: AsyncClient):
    """The review-scoped adaptation candidates endpoint should return all candidates."""
    review_id = await _seed_review_with_candidates(async_client)

    response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/adaptation-candidates"
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert {item["candidate_kind"] for item in data} == {"reduce_scope", "schedule_buffer"}


@pytest.mark.asyncio
async def test_list_adaptation_candidates_by_review_filters_status(async_client: AsyncClient):
    """The review-scoped adaptation endpoint should support status filtering."""
    review_id = await _seed_review_with_candidates(async_client)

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
    review_id = await _seed_review_with_candidates(async_client)

    response = await async_client.get(f"/api/v1/suggestions/reviews/{review_id}/task-candidates")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert {item["status"] for item in data} == {"pending", "dismissed"}


@pytest.mark.asyncio
async def test_list_task_candidates_by_review_filters_status(async_client: AsyncClient):
    """The review-scoped task endpoint should support status filtering."""
    review_id = await _seed_review_with_candidates(async_client)

    response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/task-candidates?status=pending"
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["status"] == "pending"
    assert data[0]["priority"] == "high"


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
    review_id = await _seed_review_with_candidates(async_client)

    adaptation_response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/adaptation-candidates?status=wrong"
    )
    task_response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/task-candidates?status=wrong"
    )

    assert adaptation_response.status_code == 400
    assert task_response.status_code == 400
