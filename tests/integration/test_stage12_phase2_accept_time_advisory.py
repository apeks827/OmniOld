"""Focused QA verification for Stage 12 Phase 2 accept-time duplicate advisory."""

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
from opti.domains.tasks.models import TaskPriority as DomainTaskPriority
from opti.domains.tasks.models import TaskStatus
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService


async def _seed_review(repository: SuggestionsRepository) -> DailyReview:
    return await repository.create_daily_review(
        DailyReview(
            id=str(uuid4()),
            date="2026-03-28",
            summary_text="Stage 12 Phase 2 verification",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )


async def _seed_candidate(repository: SuggestionsRepository, review_id: str, text: str) -> TaskCandidate:
    return await repository.create_task_candidate(
        TaskCandidate(
            id=str(uuid4()),
            review_id=review_id,
            text=text,
            priority=SuggestionTaskPriority.MEDIUM,
            reason_summary="Stage 12 Phase 2 test candidate",
            status=SuggestionStatus.PENDING,
        )
    )


async def _create_task(
    task_service: TaskService,
    connection,
    *,
    title: str,
    status: TaskStatus = TaskStatus.PENDING,
    created_at: datetime | None = None,
) -> str:
    task = await task_service.create_task(
        title=title,
        description="Existing comparison task",
        status=status,
        priority=DomainTaskPriority.MEDIUM,
        estimated_duration_minutes=30,
        tags=["test"],
    )
    if created_at is not None:
        await connection.execute(
            "UPDATE tasks SET created_at = ?, updated_at = ? WHERE id = ?",
            (created_at.isoformat(), created_at.isoformat(), task.id),
        )
        await connection.commit()
    return task.id


@pytest.mark.asyncio
async def test_accept_creates_task_and_returns_exact_duplicate_warning(
    async_client: AsyncClient,
    initialized_db,
):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    existing_task_id = await _create_task(task_service, connection, title="Buy bread")
    candidate = await _seed_candidate(suggestions_repo, review.id, "  buy bread!!  ")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["task_created"] is True
    assert data["task_id"]
    assert data["candidate"]["status"] == "accepted"
    assert data["candidate"]["materialized_task_id"] == data["task_id"]

    warning = data["duplicate_warning"]
    assert warning is not None
    assert warning["detected"] is True
    assert len(warning["similar_tasks"]) == 1
    similar = warning["similar_tasks"][0]
    assert similar["id"] == existing_task_id
    assert similar["title"] == "Buy bread"
    assert similar["similarity_score"] == 1.0


@pytest.mark.asyncio
async def test_accept_returns_high_token_overlap_warning(async_client: AsyncClient, initialized_db):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    existing_task_id = await _create_task(
        task_service,
        connection,
        title="buy bread from local bakery today",
    )
    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "buy bread from local bakery",
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["task_created"] is True

    warning = data["duplicate_warning"]
    assert warning is not None
    assert warning["detected"] is True
    assert len(warning["similar_tasks"]) == 1
    similar = warning["similar_tasks"][0]
    assert similar["id"] == existing_task_id
    assert similar["similarity_score"] > 0.8


@pytest.mark.asyncio
async def test_accept_returns_no_warning_when_no_similar_tasks(async_client: AsyncClient, initialized_db):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    await _create_task(task_service, connection, title="Schedule dentist appointment")
    candidate = await _seed_candidate(suggestions_repo, review.id, "Buy groceries for tomorrow")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["task_created"] is True
    assert data["duplicate_warning"] is None


@pytest.mark.asyncio
async def test_accept_ignores_completed_and_cancelled_tasks(async_client: AsyncClient, initialized_db):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    await _create_task(task_service, connection, title="Buy bread", status=TaskStatus.COMPLETED)
    await _create_task(task_service, connection, title="Buy bread", status=TaskStatus.CANCELLED)
    candidate = await _seed_candidate(suggestions_repo, review.id, "Buy bread")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["task_created"] is True
    assert data["duplicate_warning"] is None


@pytest.mark.asyncio
async def test_accept_ignores_tasks_older_than_7_days(async_client: AsyncClient, initialized_db):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    await _create_task(
        task_service,
        connection,
        title="Buy bread",
        created_at=datetime.now() - timedelta(days=8),
    )
    candidate = await _seed_candidate(suggestions_repo, review.id, "Buy bread")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["task_created"] is True
    assert data["duplicate_warning"] is None


@pytest.mark.asyncio
async def test_accept_checks_only_most_recent_50_recent_pending_in_progress_tasks(
    async_client: AsyncClient,
    initialized_db,
):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    base = datetime.now() - timedelta(hours=1)

    # Create a duplicate outside the most recent 50 rows.
    old_duplicate_id = await _create_task(
        task_service,
        connection,
        title="Buy bread",
        created_at=base - timedelta(minutes=60),
    )

    # Fill the 50 most recent slots with unrelated pending/in-progress tasks.
    for i in range(50):
        await _create_task(
            task_service,
            connection,
            title=f"Unrelated task {i}",
            status=TaskStatus.PENDING if i % 2 == 0 else TaskStatus.IN_PROGRESS,
            created_at=base + timedelta(seconds=i),
        )

    candidate = await _seed_candidate(suggestions_repo, review.id, "Buy bread")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["task_created"] is True
    assert data["duplicate_warning"] is None
    assert old_duplicate_id is not None


@pytest.mark.asyncio
async def test_accept_includes_in_progress_tasks_in_duplicate_advisory(
    async_client: AsyncClient,
    initialized_db,
):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    existing_task_id = await _create_task(
        task_service,
        connection,
        title="Buy bread",
        status=TaskStatus.IN_PROGRESS,
    )
    candidate = await _seed_candidate(suggestions_repo, review.id, "Buy bread")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    warning = data["duplicate_warning"]
    assert warning is not None
    assert warning["detected"] is True
    assert [task["id"] for task in warning["similar_tasks"]] == [existing_task_id]


@pytest.mark.asyncio
async def test_accept_returns_multiple_similar_tasks_when_multiple_matches_exist(
    async_client: AsyncClient,
    initialized_db,
):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    exact_id = await _create_task(task_service, connection, title="Buy bread from local bakery")
    overlap_id = await _create_task(task_service, connection, title="buy bread from local bakery today")
    candidate = await _seed_candidate(suggestions_repo, review.id, "Buy bread from local bakery")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    warning = data["duplicate_warning"]
    assert warning is not None
    ids = {item["id"] for item in warning["similar_tasks"]}
    assert exact_id in ids
    assert overlap_id in ids


@pytest.mark.asyncio
async def test_accept_is_still_idempotent_when_duplicate_warning_exists(
    async_client: AsyncClient,
    initialized_db,
):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    await _create_task(task_service, connection, title="Buy bread")
    candidate = await _seed_candidate(suggestions_repo, review.id, "Buy bread")

    first_response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )
    second_response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["task_created"] is True
    assert second_data["task_created"] is False
    assert second_data["task_id"] == first_data["task_id"]
    # Current implementation does not recompute the advisory on idempotent re-accept.
    assert second_data["duplicate_warning"] is None
