"""Integration tests for Stage 13 Phase 5 Grouped Acceptance MVP."""

from datetime import datetime
from uuid import uuid4

import pytest
from httpx import AsyncClient

from opti.domains.suggestions.models import (
    BottleneckType,
    DailyReview,
    SuggestionStatus,
    TaskCandidate,
    TaskPriority,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService


async def _seed_review(suggestions_repo: SuggestionsRepository, date: str = "2026-03-28"):
    review = DailyReview(
        id=str(uuid4()),
        date=date,
        summary_text="Test review for grouped acceptance",
        primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
        contributing_factors=[],
        evidence_refs=[],
        created_at=datetime.now(),
    )
    return await suggestions_repo.create_daily_review(review)


async def _seed_candidate(
    suggestions_repo: SuggestionsRepository,
    review_id: str,
    text: str,
    priority: TaskPriority = TaskPriority.MEDIUM,
    estimated_duration_minutes: int = 30,
    tags: list | None = None,
):
    candidate = TaskCandidate(
        id=str(uuid4()),
        review_id=review_id,
        text=text,
        priority=priority,
        reason_summary="Test reason",
        status=SuggestionStatus.PENDING,
        materialized_task_id=None,
        estimated_duration_minutes=estimated_duration_minutes,
        tags=tags,
        created_at=datetime.now(),
    )
    return await suggestions_repo.create_task_candidate(candidate)


@pytest.mark.asyncio
async def test_group_accept_all_succeed_returns_200(async_client: AsyncClient, initialized_db):
    """Group accept with all candidates succeeding returns 200."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_repo = TaskRepository(connection)

    review = await _seed_review(suggestions_repo)

    # Create 3 errand-like candidates that will group
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Buy milk",
        estimated_duration_minutes=15,
        tags=["shopping"],
    )
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Pick up package",
        estimated_duration_minutes=20,
        tags=["errand"],
    )
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Drop off dry cleaning",
        estimated_duration_minutes=10,
        tags=["errand"],
    )
    # Get the review to find the actual group_id
    response = await async_client.get(f"/api/v1/suggestions/daily-review/{review.date}")
    assert response.status_code == 200
    data = response.json()
    groups = data["task_candidate_groups"]
    assert len(groups) == 1
    group = groups[0]
    group_id = group["group_id"]
    expected_candidate_ids = set(group["candidate_ids"])

    # Accept the group
    accept_response = await async_client.post(
        f"/api/v1/suggestions/task-candidate-groups/{group_id}/accept",
        params={"materialization_option": "create_today"},
    )

    assert accept_response.status_code == 200
    accept_data = accept_response.json()
    assert accept_data["accepted_count"] == len(expected_candidate_ids)
    assert accept_data["failed_count"] == 0
    assert len(accept_data["accepted"]) == len(expected_candidate_ids)
    assert len(accept_data["failures"]) == 0
    assert {item["candidate_id"] for item in accept_data["accepted"]} == expected_candidate_ids
    assert "batch-2026-03-28" in accept_data["shared_batch_tag"]

    # Verify all tasks created with shared batch tag
    for item in accept_data["accepted"]:
        task = await task_repo.get_task_by_id(item["task_id"])
        assert accept_data["shared_batch_tag"] in (task.tags or [])


@pytest.mark.asyncio
async def test_group_accept_no_pending_members_returns_404(
    async_client: AsyncClient,
    initialized_db,
):
    """Group accept with no pending members returns 404."""
    response = await async_client.post(
        "/api/v1/suggestions/task-candidate-groups/nonexistent-group/accept",
        params={"materialization_option": "create_today"},
    )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_group_accept_with_attach_to_task_applies_shared_tag(
    async_client: AsyncClient,
    initialized_db,
):
    """Group accept with attach_to_task applies shared batch tag to target task."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    task_repo = TaskRepository(connection)

    # Create target task
    target_task = await task_service.create_task(
        title="Target task",
        description="Target",
        priority=TaskPriority.MEDIUM,
        estimated_duration_minutes=60,
    )

    review = await _seed_review(suggestions_repo)

    # Create 2 candidates that will group
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Buy groceries",
        estimated_duration_minutes=20,
        tags=["shopping"],
    )
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Pick up prescription",
        estimated_duration_minutes=15,
        tags=["errand"],
    )

    # Get the group_id
    response = await async_client.get(f"/api/v1/suggestions/daily-review/{review.date}")
    assert response.status_code == 200
    groups = response.json()["task_candidate_groups"]
    assert len(groups) == 1
    group = groups[0]
    group_id = group["group_id"]
    expected_count = len(group["candidate_ids"])

    # Accept group with attach_to_task
    accept_response = await async_client.post(
        f"/api/v1/suggestions/task-candidate-groups/{group_id}/accept",
        params={
            "materialization_option": "attach_to_task",
            "attach_to_task_id": target_task.id,
        },
    )

    assert accept_response.status_code == 200
    accept_data = accept_response.json()
    assert accept_data["accepted_count"] == expected_count
    shared_tag = accept_data["shared_batch_tag"]

    # Verify target task received shared batch tag
    updated_target = await task_repo.get_task_by_id(target_task.id)
    assert shared_tag in (updated_target.tags or [])

    # Verify all created tasks also have the shared tag
    for item in accept_data["accepted"]:
        task = await task_repo.get_task_by_id(item["task_id"])
        assert shared_tag in (task.tags or [])


@pytest.mark.asyncio
async def test_group_accept_invalid_materialization_option_returns_400(async_client: AsyncClient):
    """Group accept with invalid materialization_option returns 400."""
    response = await async_client.post(
        "/api/v1/suggestions/task-candidate-groups/test-group/accept",
        params={"materialization_option": "invalid_option"},
    )

    assert response.status_code == 400
    assert "invalid" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_group_accept_attach_without_task_id_returns_400(async_client: AsyncClient):
    """Group accept with attach_to_task but no attach_to_task_id returns 400."""
    response = await async_client.post(
        "/api/v1/suggestions/task-candidate-groups/test-group/accept",
        params={"materialization_option": "attach_to_task"},
    )

    assert response.status_code == 400
    assert "required" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_group_accept_creates_independent_tasks_not_subtasks(
    async_client: AsyncClient,
    initialized_db,
):
    """Group accept creates N independent tasks, not parent/subtask structure."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_repo = TaskRepository(connection)

    review = await _seed_review(suggestions_repo)

    for i in range(3):
        await _seed_candidate(
            suggestions_repo,
            review.id,
            f"Errand task {i + 1}",
            estimated_duration_minutes=15,
            tags=["errand"],
        )

    # Get the group_id
    response = await async_client.get(f"/api/v1/suggestions/daily-review/{review.date}")
    assert response.status_code == 200
    groups = response.json()["task_candidate_groups"]
    assert len(groups) == 1
    group = groups[0]
    group_id = group["group_id"]
    expected_count = len(group["candidate_ids"])

    # Accept the group
    accept_response = await async_client.post(
        f"/api/v1/suggestions/task-candidate-groups/{group_id}/accept",
        params={"materialization_option": "create_today"},
    )

    assert accept_response.status_code == 200
    accept_data = accept_response.json()

    # Verify all tasks are independent (no parent_task_id or similar field)
    assert accept_data["accepted_count"] == expected_count
    for item in accept_data["accepted"]:
        task = await task_repo.get_task_by_id(item["task_id"])
        # Tasks table has no parent_task_id column in Stage 13 MVP
        # All tasks share only the batch tag, nothing else
        assert accept_data["shared_batch_tag"] in (task.tags or [])


@pytest.mark.asyncio
async def test_group_accept_partial_failure_returns_207(
    async_client: AsyncClient,
    initialized_db,
):
    """Group accept with partial failure returns 207 Multi-Status."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))

    review = await _seed_review(suggestions_repo)

    # Create 3 candidates
    cand1 = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Buy milk",
        estimated_duration_minutes=15,
        tags=["shopping"],
    )
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Pick up package",
        estimated_duration_minutes=20,
        tags=["errand"],
    )
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Drop off mail",
        estimated_duration_minutes=10,
        tags=["errand"],
    )

    # Get the original group_id before accepting cand1
    response = await async_client.get(f"/api/v1/suggestions/daily-review/{review.date}")
    assert response.status_code == 200
    groups = response.json()["task_candidate_groups"]
    assert len(groups) == 1
    group = groups[0]
    group_id = group["group_id"]
    original_count = len(group["candidate_ids"])

    # Accept cand1 individually to create partial-failure scenario
    task1 = await task_service.create_task(
        title=cand1.text,
        description=cand1.reason_summary,
        priority=TaskPriority.MEDIUM,
    )
    await suggestions_repo.update_task_candidate_materialization(
        candidate_id=cand1.id,
        status=SuggestionStatus.ACCEPTED,
        materialized_task_id=task1.id,
    )

    # Accept the group using the original group_id
    accept_response = await async_client.post(
        f"/api/v1/suggestions/task-candidate-groups/{group_id}/accept",
        params={"materialization_option": "create_today"},
    )

    # Should return 207 with partial success
    assert accept_response.status_code == 207
    accept_data = accept_response.json()
    assert accept_data["accepted_count"] == original_count - 1
    assert accept_data["failed_count"] == 1
    assert len(accept_data["accepted"]) == original_count - 1
    assert len(accept_data["failures"]) == 1
    assert accept_data["failures"][0]["candidate_id"] == cand1.id
