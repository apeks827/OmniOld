"""Integration tests for Stage 13 Phase 4 grouped suggestions API contract."""

from datetime import datetime
from uuid import uuid4

import pytest
from httpx import AsyncClient

from opti.domains.calendar.repository import CalendarRepository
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


async def _seed_review(suggestions_repo: SuggestionsRepository):
    review = DailyReview(
        id=str(uuid4()),
        date="2026-03-28",
        summary_text="Busy day with many tasks",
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
    estimated_duration_minutes: int = 60,
    tags: list | None = None,
):
    candidate = TaskCandidate(
        id=str(uuid4()),
        review_id=review_id,
        text=text,
        priority=priority,
        reason_summary="Needs follow-up",
        status=SuggestionStatus.PENDING,
        materialized_task_id=None,
        estimated_duration_minutes=estimated_duration_minutes,
        tags=tags,
        created_at=datetime.now(),
    )
    return await suggestions_repo.create_task_candidate(candidate)


@pytest.mark.asyncio
async def test_daily_review_includes_errand_task_candidate_group(
    async_client: AsyncClient, initialized_db
):
    """Daily review should expose grouped errand candidates via task_candidate_groups."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    cand1 = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Buy milk and bread",
        estimated_duration_minutes=20,
        tags=["shopping"],
    )
    cand2 = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Pick up package from post office",
        estimated_duration_minutes=25,
        tags=["errand"],
    )
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Write project notes",
        estimated_duration_minutes=45,
        tags=["work"],
    )

    response = await async_client.get(f"/api/v1/suggestions/daily-review/{review.date}")

    assert response.status_code == 200
    data = response.json()

    assert "task_candidate_groups" in data
    groups = data["task_candidate_groups"]
    assert isinstance(groups, list)
    assert len(groups) == 1

    group = groups[0]
    assert group["group_id"] == "errand_batch"
    assert group["group_type"] == "errand_batch"
    assert set(group["candidate_ids"]) == {cand1.id, cand2.id}
    assert isinstance(group["group_reason"], str)
    assert group["group_reason"]

    # Grouped suggestions remain metadata only
    forbidden = {
        "parent_task_id",
        "subtasks",
        "children",
        "batch_accept",
        "grouped_materialization",
        "parent_task",
        "subtask_ids",
        "child_task_ids",
        "task_ids",
        "materialized_task_ids",
        "shared_batch_tag",
        "action_spec",
        "accept_all",
        "auto_accept",
        "planner_output",
        "route_plan",
    }
    assert not (set(group.keys()) & forbidden)
    assert set(group.keys()) == {"group_id", "group_type", "candidate_ids", "group_reason"}


@pytest.mark.asyncio
async def test_review_task_candidates_endpoint_remains_backward_compatible_without_group_field(
    async_client: AsyncClient, initialized_db
):
    """Review-scoped task candidates list should remain candidate-only."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Buy milk and bread",
        estimated_duration_minutes=20,
        tags=["shopping"],
    )
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Pick up package from post office",
        estimated_duration_minutes=25,
        tags=["errand"],
    )

    response = await async_client.get(f"/api/v1/suggestions/reviews/{review.id}/task-candidates")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 2
    assert all("task_candidate_groups" not in item for item in data)
    assert all("grouped_materialization" not in item for item in data)
    assert all("parent_task_id" not in item for item in data)
    assert all("subtasks" not in item for item in data)


@pytest.mark.asyncio
async def test_daily_review_includes_related_work_group_for_same_target_task(
    async_client: AsyncClient, initialized_db
):
    """Daily review should group multiple related-work candidates."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    existing_task = await task_service.create_task(
        title="Project alpha planning",
        description="",
        estimated_duration_minutes=60,
        tags=["work", "project:alpha", "planning"],
    )

    cand1 = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Update project alpha timeline",
        estimated_duration_minutes=30,
        tags=["work", "project:alpha", "planning"],
    )
    cand2 = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Review project alpha milestones",
        estimated_duration_minutes=25,
        tags=["work", "project:alpha", "review"],
    )

    response = await async_client.get(f"/api/v1/suggestions/daily-review/{review.date}")

    assert response.status_code == 200
    data = response.json()

    groups = data["task_candidate_groups"]
    assert len(groups) == 1
    group = groups[0]
    assert group["group_id"] == f"related_work_{existing_task.id}"
    assert group["group_type"] == "related_work"
    assert set(group["candidate_ids"]) == {cand1.id, cand2.id}
    assert "Project alpha planning" in group["group_reason"]


@pytest.mark.asyncio
async def test_daily_review_without_qualified_cluster_returns_empty_groups(
    async_client: AsyncClient, initialized_db
):
    """No grouped suggestions should be returned when no 2+ candidate cluster exists."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Write one-off note",
        estimated_duration_minutes=15,
        tags=["misc"],
    )
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Another unrelated task",
        estimated_duration_minutes=35,
        tags=["different"],
    )

    response = await async_client.get(f"/api/v1/suggestions/daily-review/{review.date}")

    assert response.status_code == 200
    data = response.json()
    assert data["task_candidate_groups"] == []

    # Existing payload shape remains intact
    assert "review" in data
    assert "adaptation_candidates" in data
    assert "task_candidates" in data
    assert isinstance(data["task_candidates"], list)


@pytest.mark.asyncio
async def test_grouped_suggestions_do_not_change_task_candidate_materialization_model(
    async_client: AsyncClient, initialized_db
):
    """Grouped suggestions should not change accept/schema contract in Phase 4."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Buy milk and bread",
        estimated_duration_minutes=20,
        tags=["shopping"],
    )
    await _seed_candidate(
        suggestions_repo,
        review.id,
        "Pick up package from post office",
        estimated_duration_minutes=25,
        tags=["errand"],
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()

    # Existing single-candidate accept contract remains authoritative
    assert data["candidate"]["id"] == candidate.id
    assert data["candidate"]["status"] == "accepted"
    assert isinstance(data["task_id"], str)
    assert data["task_created"] in (True, False)

    # No grouped acceptance contract introduced here
    forbidden = {
        "group_acceptance",
        "batch_accept",
        "accepted_count",
        "selected_candidates",
        "task_candidate_groups",
        "created_task_ids",
        "parent_task_id",
        "subtasks",
        "grouped_materialization",
        "shared_batch_tag",
    }
    assert not (set(data.keys()) & forbidden)

    # Persisted candidate still has no grouping fields stored on row model
    persisted = await suggestions_repo.get_task_candidate_by_id(candidate.id)
    assert persisted is not None
    assert not hasattr(persisted, "group_id")
    assert not hasattr(persisted, "group_type")
    assert not hasattr(persisted, "group_reason")
    assert not hasattr(persisted, "task_candidate_groups")


@pytest.mark.asyncio
async def test_daily_review_includes_event_attached_group_when_calendar_slots_exist(
    async_client: AsyncClient, initialized_db
):
    """Daily review should group event-attached candidates when same-day calendar slots exist."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    calendar_repo = CalendarRepository(connection)
    review = await _seed_review(suggestions_repo)

    # Seed same-day calendar slot
    review_date = datetime.fromisoformat(review.date).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    await calendar_repo.create_slot(
        title="Daily Standup",
        start_time=review_date.replace(hour=10, minute=0),
        end_time=review_date.replace(hour=10, minute=30),
    )

    cand1 = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Prepare slides before standup",
        estimated_duration_minutes=20,
        tags=["work"],
    )
    cand2 = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Send notes after standup",
        estimated_duration_minutes=15,
        tags=["work"],
    )

    response = await async_client.get(f"/api/v1/suggestions/daily-review/{review.date}")

    assert response.status_code == 200
    data = response.json()

    groups = data["task_candidate_groups"]
    assert len(groups) == 1

    group = groups[0]
    assert group["group_type"] == "event_attached"
    assert set(group["candidate_ids"]) == {cand1.id, cand2.id}
    assert "Daily Standup" in group["group_reason"]
    assert set(group.keys()) == {"group_id", "group_type", "candidate_ids", "group_reason"}

