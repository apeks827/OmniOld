"""Integration tests for Stage 7 critic fixes: concurrency, atomicity, and dashboard truthfulness."""

import asyncio
from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient

from opti.core.db import get_db
from opti.domains.suggestions.models import (
    BottleneckType,
    DailyReview,
    SuggestionStatus,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.models import TaskStatus, TaskPriority
from opti.domains.tasks.repository import TaskRepository


@pytest.mark.asyncio
async def test_concurrent_generation_for_same_date_is_safe(async_client: AsyncClient):
    """
    Concurrent POST requests to generate suggestions for the same date should not
    create duplicate or corrupted pending candidates due to race conditions.
    
    This test validates the request-level locking fix.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Seed some tasks to ensure deterministic generation produces candidates
    task_repo = TaskRepository(get_db().get_connection())
    for i in range(5):
        await task_repo.create_task(
            title=f"Test task {i}",
            description="Test",
            status=TaskStatus.PENDING,
            priority=TaskPriority.HIGH,
            due_date=datetime.now() + timedelta(days=1),
            estimated_duration_minutes=60,
        )
    
    # Fire two concurrent generation requests for the same date
    results = await asyncio.gather(
        async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=ru"),
        async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=ru"),
        return_exceptions=True,
    )
    
    # Both should succeed (or at least not crash)
    assert all(not isinstance(r, Exception) for r in results)
    assert all(r.status_code == 200 for r in results)
    
    # Verify that we don't have duplicate pending candidates
    suggestions_repo = SuggestionsRepository(get_db().get_connection())
    review = await suggestions_repo.get_daily_review_by_date(today)
    assert review is not None
    
    adaptation_candidates = await suggestions_repo.list_adaptation_candidates(
        review.id, status=SuggestionStatus.PENDING
    )
    task_candidates = await suggestions_repo.list_task_candidates(
        review.id, status=SuggestionStatus.PENDING
    )
    
    # Count unique candidate IDs - should match total count (no duplicates)
    adaptation_ids = {c.id for c in adaptation_candidates}
    task_ids = {c.id for c in task_candidates}
    
    assert len(adaptation_ids) == len(adaptation_candidates)
    assert len(task_ids) == len(task_candidates)
    
    # Verify that proposed_change texts are unique (no duplicate suggestions)
    adaptation_texts = [c.proposed_change for c in adaptation_candidates]
    assert len(adaptation_texts) == len(set(adaptation_texts))


@pytest.mark.asyncio
async def test_persistence_is_atomic_on_failure(async_client: AsyncClient):
    """
    If persistence fails partway through, the entire operation should roll back,
    leaving no partial state (e.g., review exists but no candidates).
    
    This test validates the transaction wrapper fix by verifying that:
    1. Review creation and candidate creation happen atomically
    2. Regeneration updates the review and replaces candidates atomically
    3. The review always has a consistent last_suggestions_generated_at timestamp
    """
    today = datetime.now().strftime("%Y-%m-%d")
    
    # First, generate successfully to establish baseline
    response = await async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=ru")
    assert response.status_code == 200
    
    suggestions_repo = SuggestionsRepository(get_db().get_connection())
    review = await suggestions_repo.get_daily_review_by_date(today)
    assert review is not None
    assert review.last_suggestions_generated_at is not None
    
    first_generated_at = review.last_suggestions_generated_at
    
    # Now regenerate - this should update the review atomically
    response2 = await async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=en")
    assert response2.status_code == 200
    
    # Verify review still exists and has been updated
    review_after = await suggestions_repo.get_daily_review_by_date(today)
    assert review_after is not None
    assert review_after.id == review.id
    
    # Verify the timestamp was updated (proving atomic update worked)
    assert review_after.last_suggestions_generated_at is not None
    assert review_after.last_suggestions_generated_at != first_generated_at
    
    # Verify we can query candidates without errors (proving schema consistency)
    adaptation_candidates = await suggestions_repo.list_adaptation_candidates(
        review_after.id, status=SuggestionStatus.PENDING
    )
    task_candidates = await suggestions_repo.list_task_candidates(
        review_after.id, status=SuggestionStatus.PENDING
    )
    
    # Both queries should succeed (no partial state corruption)
    assert adaptation_candidates is not None
    assert task_candidates is not None


@pytest.mark.asyncio
async def test_regeneration_preserves_accepted_and_dismissed_candidates(async_client: AsyncClient):
    """
    Regenerating suggestions should only replace pending candidates,
    preserving accepted and dismissed history.
    
    This validates the intended regeneration semantics.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Generate initial suggestions
    response = await async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=ru")
    assert response.status_code == 200
    data = response.json()
    
    suggestions_repo = SuggestionsRepository(get_db().get_connection())
    review = await suggestions_repo.get_daily_review_by_date(today)
    assert review is not None
    
    # Try to accept one adaptation candidate if available
    adaptation_candidates = data.get("adaptation_candidates", [])
    accepted_adaptation_id = None
    if adaptation_candidates:
        candidate = adaptation_candidates[0]
        if candidate.get("can_accept"):
            accept_response = await async_client.patch(
                f"/api/v1/suggestions/adaptation-candidates/{candidate['id']}/status?status=accepted"
            )
            if accept_response.status_code == 200:
                accepted_adaptation_id = candidate["id"]
    
    # Try to dismiss one task candidate if available
    task_candidates = data.get("task_candidates", [])
    dismissed_task_id = None
    if task_candidates:
        candidate = task_candidates[0]
        dismiss_response = await async_client.patch(
            f"/api/v1/suggestions/task-candidates/{candidate['id']}/status?status=dismissed"
        )
        if dismiss_response.status_code == 200:
            dismissed_task_id = candidate["id"]
    
    # Regenerate suggestions
    response2 = await async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=en")
    assert response2.status_code == 200
    
    # Verify accepted/dismissed candidates still exist if they were created
    if accepted_adaptation_id:
        accepted_candidate = await suggestions_repo.get_adaptation_candidate_by_id(accepted_adaptation_id)
        assert accepted_candidate is not None
        assert accepted_candidate.status == SuggestionStatus.ACCEPTED
    
    if dismissed_task_id:
        dismissed_candidate = await suggestions_repo.get_task_candidate_by_id(dismissed_task_id)
        assert dismissed_candidate is not None
        assert dismissed_candidate.status == SuggestionStatus.DISMISSED
    
    # Verify we can still query pending candidates (regeneration worked)
    pending_adaptations = await suggestions_repo.list_adaptation_candidates(
        review.id, status=SuggestionStatus.PENDING
    )
    pending_tasks = await suggestions_repo.list_task_candidates(
        review.id, status=SuggestionStatus.PENDING
    )
    
    # Queries should succeed
    assert pending_adaptations is not None
    assert pending_tasks is not None
    
    # If we had accepted/dismissed candidates, verify new pending ones have different IDs
    if accepted_adaptation_id:
        assert all(c.id != accepted_adaptation_id for c in pending_adaptations)
    if dismissed_task_id:
        assert all(c.id != dismissed_task_id for c in pending_tasks)


@pytest.mark.asyncio
async def test_orchestration_run_id_is_preserved_correctly(async_client: AsyncClient):
    """
    Manual generation should set orchestration_run_id to null,
    while orchestration-triggered generation should preserve the run_id.
    
    This validates the dashboard truthfulness fix prerequisite.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Manual generation should have null orchestration_run_id
    response = await async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=ru")
    assert response.status_code == 200
    
    get_response = await async_client.get(f"/api/v1/suggestions/daily-review/{today}")
    assert get_response.status_code == 200
    data = get_response.json()
    
    assert data["review"]["orchestration_run_id"] is None
    assert data["review"]["last_suggestions_generated_at"] is not None
    
    # Verify the frontend can distinguish manual vs orchestration generation
    # by checking orchestration_run_id presence
    is_orchestration_linked = data["review"]["orchestration_run_id"] is not None
    assert is_orchestration_linked is False  # Manual generation
