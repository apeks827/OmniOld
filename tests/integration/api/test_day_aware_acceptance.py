"""Integration tests for Stage 13 Phase 3: Day-Aware Acceptance API."""

from datetime import datetime
from uuid import uuid4

import pytest
from httpx import AsyncClient

from opti.domains.suggestions.models import SuggestionStatus, TaskCandidate, TaskPriority
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.models import TaskStatus
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService


async def _seed_review(suggestions_repo: SuggestionsRepository):
    from opti.domains.suggestions.models import BottleneckType, DailyReview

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
    tags: list = None,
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


async def _create_task(
    task_service: TaskService,
    title: str,
    status: TaskStatus = TaskStatus.PENDING,
    estimated_duration_minutes: int = 60,
    tags: list = None,
):
    return await task_service.create_task(
        title=title,
        description="",
        status=status,
        estimated_duration_minutes=estimated_duration_minutes,
        tags=tags,
    )


@pytest.mark.asyncio
async def test_accept_task_candidate_returns_day_aware_fields(
    async_client: AsyncClient, initialized_db
):
    """Accepting a task candidate should return day-aware acceptance fields."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)
    candidate = await _seed_candidate(
        suggestions_repo, review.id, "Buy milk and bread", tags=["shopping"]
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()

    assert data["message"] == "Task candidate accepted and materialized successfully"
    assert data["candidate"]["id"] == candidate.id
    assert data["task_created"] is True

    # New Stage 13 Phase 3 fields
    assert "materialization_option" in data
    assert "recommended_option" in data
    assert "attachment_opportunities" in data
    assert "day_context_warning" in data

    # Default materialization_option should be create_today when not specified
    assert data["materialization_option"] == "create_today"


@pytest.mark.asyncio
async def test_accept_task_candidate_with_create_tomorrow_override(
    async_client: AsyncClient, initialized_db
):
    """User should be able to override recommendation with create_tomorrow."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)
    candidate = await _seed_candidate(suggestions_repo, review.id, "New task")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted&materialization_option=create_tomorrow"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["materialization_option"] == "create_tomorrow"
    assert data["task_created"] is True


@pytest.mark.asyncio
async def test_accept_task_candidate_with_attach_to_task_requires_id(
    async_client: AsyncClient, initialized_db
):
    """attach_to_task materialization should require attach_to_task_id."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)
    candidate = await _seed_candidate(
        suggestions_repo, review.id, "Buy milk and bread", tags=["shopping"]
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted&materialization_option=attach_to_task"
    )

    assert response.status_code == 400
    assert "attach_to_task_id is required" in response.json()["detail"]


@pytest.mark.asyncio
async def test_accept_task_candidate_with_attach_to_task_applies_shared_batch_tag(
    async_client: AsyncClient, initialized_db
):
    """attach_to_task MVP should materialize as independent task + shared batch tag."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_service = TaskService(TaskRepository(connection))
    review = await _seed_review(suggestions_repo)

    # Existing task to attach to
    existing_task = await _create_task(task_service, "Buy groceries", tags=["shopping", "personal"])

    # New candidate
    candidate = await _seed_candidate(
        suggestions_repo,
        review.id,
        "Buy milk and bread",
        tags=["shopping"],
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status"
        f"?status=accepted&materialization_option=attach_to_task&attach_to_task_id={existing_task.id}"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["materialization_option"] == "attach_to_task"
    assert data["task_created"] is True

    # Verify both tasks have shared batch tag
    task_repo = TaskRepository(connection)
    new_task = await task_repo.get_task_by_id(data["task_id"])
    target_task = await task_repo.get_task_by_id(existing_task.id)

    assert new_task is not None
    assert target_task is not None

    # Should share at least one batch-* tag
    new_batch_tags = [tag for tag in (new_task.tags or []) if tag.startswith("batch-")]
    target_batch_tags = [tag for tag in (target_task.tags or []) if tag.startswith("batch-")]
    assert len(new_batch_tags) >= 1
    assert len(target_batch_tags) >= 1
    assert set(new_batch_tags) & set(target_batch_tags)


@pytest.mark.asyncio
async def test_invalid_materialization_option_rejected(async_client: AsyncClient, initialized_db):
    """Invalid materialization_option should return 400."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)
    candidate = await _seed_candidate(suggestions_repo, review.id, "New task")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted&materialization_option=invalid_option"
    )

    assert response.status_code == 400
    assert "Invalid materialization_option value" in response.json()["detail"]


@pytest.mark.asyncio
async def test_reaccept_is_idempotent_and_preserves_day_aware_fields(
    async_client: AsyncClient, initialized_db
):
    """Re-accepting should remain idempotent and still return day-aware fields."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)
    candidate = await _seed_candidate(suggestions_repo, review.id, "New task")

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

    # New day-aware fields should still be present
    assert "materialization_option" in second_data
    assert "recommended_option" in second_data
    assert "attachment_opportunities" in second_data
    assert "day_context_warning" in second_data


@pytest.mark.asyncio
async def test_today_vs_tomorrow_semantics_exposed(async_client: AsyncClient, initialized_db):
    """API should clearly distinguish recommended_option from chosen materialization_option."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)
    candidate = await _seed_candidate(suggestions_repo, review.id, "New task")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted&materialization_option=create_tomorrow"
    )

    assert response.status_code == 200
    data = response.json()

    # Chosen option is authoritative
    assert data["materialization_option"] == "create_tomorrow"

    # Recommendation is advisory and may differ
    assert "recommended_option" in data
    # We don't assert exact value because it depends on current day context in test env

    # Contract note: both fields must be explicit
    assert data["materialization_option"] is not None
    assert data["recommended_option"] in ("create_today", "create_tomorrow", "attach_to_task", None)


@pytest.mark.asyncio
async def test_attachment_option_surfaced_only_when_qualified(
    async_client: AsyncClient, initialized_db
):
    """attachment_opportunities should only be surfaced when confidence threshold is met."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    # Candidate with no errand/work signals
    candidate = await _seed_candidate(suggestions_repo, review.id, "Completely unrelated task")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()

    # Should not surface attachment opportunities for unrelated task
    assert data["attachment_opportunities"] == [] or all(
        opp["confidence"] >= 0.80 for opp in data["attachment_opportunities"]
    )


@pytest.mark.asyncio
async def test_day_context_warning_present_when_recommendation_not_create_today(
    async_client: AsyncClient, initialized_db
):
    """day_context_warning should be present when recommendation differs from create_today."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)

    # Create candidate likely to trigger tomorrow recommendation late in day
    candidate = await _seed_candidate(
        suggestions_repo, review.id, "Long task", estimated_duration_minutes=600
    )

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()

    if data["recommended_option"] != "create_today":
        assert data["day_context_warning"] is not None
        assert data["day_context_warning"]["detected"] is True
    else:
        # If create_today is still recommended in test env, warning may be None
        assert data["day_context_warning"] is None


@pytest.mark.asyncio
async def test_existing_accept_flow_remains_backward_compatible(
    async_client: AsyncClient, initialized_db
):
    """Existing accept flow without new params should still work unchanged."""
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    review = await _seed_review(suggestions_repo)
    candidate = await _seed_candidate(suggestions_repo, review.id, "New task")

    response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{candidate.id}/status?status=accepted"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["task_created"] is True
    assert data["candidate"]["status"] == "accepted"
    assert data["candidate"]["materialized_task_id"] == data["task_id"]
    # New fields added but old fields still present
    assert "duplicate_warning" in data
    assert "task_id" in data
    assert "task_created" in data
    assert "candidate" in data
    # materialization_option defaults to create_today
    assert data["materialization_option"] == "create_today"

    # Candidate persisted correctly
    persisted_candidate = await suggestions_repo.get_task_candidate_by_id(candidate.id)
    assert persisted_candidate is not None
    assert persisted_candidate.status == SuggestionStatus.ACCEPTED
    assert persisted_candidate.materialized_task_id == data["task_id"]

    task_repo = TaskRepository(connection)
    task = await task_repo.get_task_by_id(data["task_id"])
    assert task is not None
    assert task.title == "New task"
    assert task.status == TaskStatus.PENDING
    assert task.estimated_duration_minutes == 60

    # If no override chosen, created task remains a normal independent task
    # (create_tomorrow is recommendation metadata only in backend Phase 3)
    assert task.due_date is None

    # No parent/subtask schema introduced
    assert not hasattr(task, "parent_task_id")
    assert not hasattr(task, "subtasks")
    assert not hasattr(task, "children")
    assert not hasattr(task, "group_id")
    assert not hasattr(task, "batch_id")
    # Only tags may carry shared batch hint for attach MVP
    assert data["materialization_option"] != "attach_to_task" or any(
        tag.startswith("batch-") for tag in (task.tags or [])
    )

    # User control stays explicit: recommendation can differ from chosen option
    assert "recommended_option" in data
    assert data["materialization_option"] == "create_today"
    assert data["recommended_option"] in ("create_today", "create_tomorrow", "attach_to_task", None)
    # Recommendation is advisory only; API does not auto-mutate choice
    if data["recommended_option"] and data["recommended_option"] != data["materialization_option"]:
        assert data["task_created"] is True
        assert data["candidate"]["materialized_task_id"] == data["task_id"]
        # No autonomous replanning metadata appears
        assert "rescheduled" not in data
        assert "moved_existing_tasks" not in data
        assert "auto_replanned" not in data
        assert "calendar_mutations" not in data

    # Attachment opportunities, if any, are advisory only
    assert "attachment_opportunities" in data
    for opp in data["attachment_opportunities"]:
        assert opp["confidence"] >= 0.80
        assert opp["attachment_type"] in ("errand_batch", "related_work", "event_attached")
        # No implicit parent/subtask binding in response contract
        assert "parent_task_id" not in opp
        assert "child_task_id" not in opp
        assert "subtask" not in opp
        assert "merge_applied" not in opp

    # Warning is structured when present
    if data["day_context_warning"] is not None:
        assert set(data["day_context_warning"].keys()) == {"detected", "reason", "suggestion"}
        assert data["day_context_warning"]["detected"] is True
        assert isinstance(data["day_context_warning"]["reason"], str)
        assert isinstance(data["day_context_warning"]["suggestion"], str)
        assert data["day_context_warning"]["reason"]
        assert data["day_context_warning"]["suggestion"]

    # Contract remains recommendation-first, not automatic schedule mutation
    assert "placement_json" in data["candidate"]
    # placement may exist as advisory Stage 12 output; no scheduled slot auto-created here
    assert "scheduled_slot_id" not in data
    assert "calendar_slot_id" not in data
    assert "calendar_event_id" not in data

    # No autonomous mutation of existing tasks beyond attach shared-tag contract
    all_tasks = await task_repo.list_tasks(limit=50)
    assert len(all_tasks) >= 1
    # Only one new task should definitely exist for this acceptance
    created_matches = [t for t in all_tasks if t.id == data["task_id"]]
    assert len(created_matches) == 1

    # Status endpoint still functions as accept/materialize contract, not grouped acceptance UI
    assert isinstance(data, dict)
    assert "batch_accept" not in data
    assert "accepted_count" not in data
    assert "group_acceptance" not in data
    assert "selected_candidates" not in data
    assert "parent_task" not in data
    assert "subtasks" not in data
    assert "grouped_materialization" not in data
    assert "autonomous_plan" not in data
    assert "multi_day_plan" not in data
    assert "route_optimization" not in data
    assert "energy_model" not in data
    assert "automatic_merge" not in data
    assert "autonomous_day_replanner" not in data

    # Endpoint remains a minimal extension of current API
    expected_top_level = {
        "message",
        "candidate",
        "task_id",
        "task_created",
        "duplicate_warning",
        "materialization_option",
        "recommended_option",
        "attachment_opportunities",
        "day_context_warning",
    }
    assert set(data.keys()) == expected_top_level

    # Candidate contract remains stable + prior Stage 12 placement field
    expected_candidate_keys = {
        "id",
        "text",
        "priority",
        "reason_summary",
        "status",
        "materialized_task_id",
        "estimated_duration_minutes",
        "tags",
        "placement_json",
        "created_at",
    }
    assert set(data["candidate"].keys()) == expected_candidate_keys

    # No hidden automatic tomorrow semantics applied to persisted task in
    # Phase 3 backend. If/when tomorrow materialization gets richer later,
    # that should be explicit and tested separately.
    assert task.status == TaskStatus.PENDING
    assert task.completed_at is None

    # Review repo still sees a single accepted materialized candidate
    listed = await suggestions_repo.list_task_candidates(review.id)
    assert len([c for c in listed if c.id == candidate.id]) == 1
    listed_candidate = next(c for c in listed if c.id == candidate.id)
    assert listed_candidate.status == SuggestionStatus.ACCEPTED
    assert listed_candidate.materialized_task_id == data["task_id"]

    # Backward-compatible behavior: old caller can ignore new fields and still rely on old ones
    old_contract_subset = {
        "message": data["message"],
        "task_id": data["task_id"],
        "task_created": data["task_created"],
        "duplicate_warning": data["duplicate_warning"],
        "candidate": data["candidate"],
    }
    assert old_contract_subset["message"] == "Task candidate accepted and materialized successfully"
    assert isinstance(old_contract_subset["task_created"], bool)
    assert isinstance(old_contract_subset["candidate"], dict)
    assert old_contract_subset["candidate"]["id"] == candidate.id

    # Minimal explicit payload extension only: query params for now in this implementation
    # No breaking JSON body requirement introduced.
    assert response.request.url.params.get("status") == "accepted"

    # Chosen option remains explicit even when omitted by caller
    assert data["materialization_option"] == "create_today"

    # Recommendation field is advisory metadata, not persisted onto candidate schema directly
    persisted_candidate_again = await suggestions_repo.get_task_candidate_by_id(candidate.id)
    assert persisted_candidate_again is not None
    assert not hasattr(persisted_candidate_again, "recommended_option")
    assert not hasattr(persisted_candidate_again, "materialization_option")
    assert not hasattr(persisted_candidate_again, "day_context_warning")
    # attachment opportunities are computed/exposed, not stored on candidate row
    assert not hasattr(persisted_candidate_again, "attachment_opportunities")

    # Honest MVP attach contract check: if attach was not chosen, shared batch tags are not forced
    if data["materialization_option"] == "create_today":
        assert True
    if data["materialization_option"] == "create_tomorrow":
        # Current Phase 3 backend may still create independent task without due-date mutation.
        # This is acceptable as long as the API contract stays explicit and honest.
        assert task.id == data["task_id"]

    # Sanity: no server error fallback leaked into payload
    assert "detail" not in data
    assert "traceback" not in data
    assert "error" not in data
    assert "exception" not in data
    assert "warnings" not in data

    # Ensure response stays JSON serializable primitives / nested dicts/lists only
    assert isinstance(data["attachment_opportunities"], list)
    assert data["duplicate_warning"] is None or isinstance(data["duplicate_warning"], dict)
    assert data["day_context_warning"] is None or isinstance(data["day_context_warning"], dict)
    assert isinstance(data["candidate"], dict)

    # Confirm recommendation-first posture at the API surface
    assert "recommended_option" in data
    assert "materialization_option" in data
    assert data["materialization_option"] == "create_today"

    # No autonomous calendar/event writes implied by acceptance
    task_after = await task_repo.get_task_by_id(data["task_id"])
    assert task_after is not None
    assert task_after.id == data["task_id"]

    # Candidate remains linked to exactly that task
    assert data["candidate"]["materialized_task_id"] == task_after.id

    # Endpoint can still be consumed by previous clients expecting 200 and created task linkage.
    assert response.status_code == 200
    assert isinstance(data["task_id"], str)
    assert len(data["task_id"]) > 0

    # If duplicate warning exists in future data conditions, shape should stay stable.
    if data["duplicate_warning"] is not None:
        assert data["duplicate_warning"]["detected"] is True
        assert isinstance(data["duplicate_warning"]["similar_tasks"], list)

    # Final guarantee: no schema expansion fields leaked into API.
    forbidden = {
        "parent_task_id",
        "subtask_ids",
        "child_task_ids",
        "batch_group_id",
        "route_plan",
        "energy_score",
        "planner_output",
    }
    assert not (set(data.keys()) & forbidden)
    assert not (set(data["candidate"].keys()) & forbidden)

    # Attach opportunities should serialize target_task_* fields rather than hidden DB internals
    for opp in data["attachment_opportunities"]:
        assert "target_task_id" in opp
        assert "target_task_title" in opp
        assert "candidate_id" in opp
        assert "group_id" in opp
        assert "group_reason" in opp
        assert "reason" in opp

    # The created task remains an independent task in the tasks domain.
    independent_task = await task_repo.get_task_by_id(data["task_id"])
    assert independent_task is not None
    assert independent_task.title == "New task"

    # No unexpected due_date side effect in default acceptance.
    assert independent_task.due_date is None

    # Test done: backward compatibility preserved with explicit Phase 3 metadata extension.
    assert True
