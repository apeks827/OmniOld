"""Focused QA verification for Stage 11 task enrichment behavior."""

from __future__ import annotations

from uuid import uuid4

import pytest

from opti.domains.operator.actions import build_operator_action_service
from opti.domains.suggestions.models import (
    BottleneckType,
    DailyReview,
    SuggestionStatus,
    TaskCandidate,
    TaskPriority as SuggestionTaskPriority,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.suggestions.task_candidate_service import TaskCandidateService
from opti.domains.tasks.models import TaskPriority as DomainTaskPriority
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService


class RecordingEnrichmentService:
    def __init__(self, *, duration: int = 60, tags: list[str] | None = None) -> None:
        self.duration = duration
        self.tags = tags or ["general"]
        self.duration_calls = 0
        self.tag_calls = 0

    async def estimate_duration(self, title: str, description: str | None, priority, reason_summary: str) -> int:
        self.duration_calls += 1
        return self.duration

    async def extract_tags(self, title: str) -> list[str]:
        self.tag_calls += 1
        return list(self.tags)


async def _seed_review(repo: SuggestionsRepository) -> DailyReview:
    return await repo.create_daily_review(
        DailyReview(
            id=str(uuid4()),
            date="2026-03-28",
            summary_text="Stage 11 verification",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )


@pytest.mark.asyncio
async def test_accept_materializes_task_with_duration_and_existing_tags_without_reextract(initialized_db):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_repo = TaskRepository(connection)
    review = await _seed_review(suggestions_repo)

    candidate = await suggestions_repo.create_task_candidate(
        TaskCandidate(
            id=str(uuid4()),
            review_id=review.id,
            text="Prepare budget summary",
            priority=SuggestionTaskPriority.HIGH,
            reason_summary="Need a concrete next step",
            estimated_duration_minutes=45,
            tags=["work", "finance"],
        )
    )

    enrichment = RecordingEnrichmentService(duration=120, tags=["should", "not", "be-used"])
    service = TaskCandidateService(suggestions_repo, TaskService(task_repo), enrichment)

    result = await service.accept_and_materialize(candidate.id)

    task = await task_repo.get_task_by_id(result.task_id)
    assert task is not None
    assert task.estimated_duration_minutes == 45
    assert task.tags == ["work", "finance"]
    assert enrichment.duration_calls == 0
    assert enrichment.tag_calls == 0

    updated_candidate = await suggestions_repo.get_task_candidate_by_id(candidate.id)
    assert updated_candidate is not None
    assert updated_candidate.tags == ["work", "finance"]
    assert updated_candidate.materialized_task_id == task.id


@pytest.mark.asyncio
async def test_accept_generates_and_persists_tags_when_missing(initialized_db):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_repo = TaskRepository(connection)
    review = await _seed_review(suggestions_repo)

    candidate = await suggestions_repo.create_task_candidate(
        TaskCandidate(
            id=str(uuid4()),
            review_id=review.id,
            text="Buy groceries for the week",
            priority=SuggestionTaskPriority.MEDIUM,
            reason_summary="Household maintenance",
            estimated_duration_minutes=None,
            tags=None,
        )
    )

    enrichment = RecordingEnrichmentService(duration=30, tags=["shopping", "personal"])
    service = TaskCandidateService(suggestions_repo, TaskService(task_repo), enrichment)

    result = await service.accept_and_materialize(candidate.id)

    task = await task_repo.get_task_by_id(result.task_id)
    assert task is not None
    assert task.estimated_duration_minutes == 30
    assert task.tags == ["shopping", "personal"]
    assert enrichment.duration_calls == 1
    assert enrichment.tag_calls == 1

    updated_candidate = await suggestions_repo.get_task_candidate_by_id(candidate.id)
    assert updated_candidate is not None
    assert updated_candidate.tags == ["shopping", "personal"]
    assert updated_candidate.materialized_task_id == task.id


@pytest.mark.asyncio
async def test_exact_title_collision_is_advisory_only_and_still_materializes_new_task(initialized_db):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_repo = TaskRepository(connection)
    task_service = TaskService(task_repo)
    review = await _seed_review(suggestions_repo)

    existing_task = await task_service.create_task(
        title="Prepare Budget Summary",
        description="Already exists",
        priority=DomainTaskPriority.MEDIUM,
        estimated_duration_minutes=50,
        tags=["work"],
    )

    candidate = await suggestions_repo.create_task_candidate(
        TaskCandidate(
            id=str(uuid4()),
            review_id=review.id,
            text="prepare budget summary",
            priority=SuggestionTaskPriority.HIGH,
            reason_summary="Exact-title collision should remain advisory in Stage 11",
            tags=None,
        )
    )

    enrichment = RecordingEnrichmentService(duration=25, tags=["finance"])
    service = TaskCandidateService(suggestions_repo, task_service, enrichment)

    result = await service.accept_and_materialize(candidate.id)

    assert result.task_created is True
    assert result.task_id != existing_task.id

    tasks = await task_repo.list_tasks()
    matching_titles = [task for task in tasks if task.title.lower() == "prepare budget summary"]
    assert len(matching_titles) == 2

    new_task = await task_repo.get_task_by_id(result.task_id)
    assert new_task.tags == ["finance"]
    assert new_task.estimated_duration_minutes == 25

    updated_candidate = await suggestions_repo.get_task_candidate_by_id(candidate.id)
    assert updated_candidate is not None
    assert updated_candidate.status == SuggestionStatus.ACCEPTED
    assert updated_candidate.materialized_task_id == result.task_id
    # Current implementation enriches and persists tags before advisory duplicate detection.
    assert updated_candidate.tags == ["finance"]
    assert updated_candidate.estimated_duration_minutes == 25
    assert enrichment.duration_calls == 1
    assert enrichment.tag_calls == 1


@pytest.mark.asyncio
async def test_build_operator_action_service_constructs_without_missing_enrichment_dependency(initialized_db):
    connection = initialized_db.get_connection()

    service = build_operator_action_service(connection)

    assert service is not None
    assert service.enrichment_service is not None


@pytest.mark.asyncio
async def test_task_candidate_api_responses_include_tags(async_client):
    repository = SuggestionsRepository(__import__("opti.core.db", fromlist=["get_db"]).get_db().get_connection())
    task_repository = TaskRepository(__import__("opti.core.db", fromlist=["get_db"]).get_db().get_connection())
    task_service = TaskService(task_repository)
    review = await _seed_review(repository)

    pending_id = str(uuid4())
    accepted_id = str(uuid4())
    materialized_task = await task_service.create_task(
        title="Tagged accepted task",
        description="Existing materialized task",
        priority=DomainTaskPriority.MEDIUM,
        estimated_duration_minutes=55,
        tags=["gamma"],
    )

    await repository.create_task_candidate(
        TaskCandidate(
            id=pending_id,
            review_id=review.id,
            text="Tagged pending candidate",
            priority=SuggestionTaskPriority.MEDIUM,
            reason_summary="Pending candidate with tags",
            tags=["alpha", "beta"],
        )
    )
    await repository.create_task_candidate(
        TaskCandidate(
            id=accepted_id,
            review_id=review.id,
            text="Tagged accepted candidate",
            priority=SuggestionTaskPriority.HIGH,
            reason_summary="Accepted candidate with tags",
            status=SuggestionStatus.ACCEPTED,
            materialized_task_id=materialized_task.id,
            estimated_duration_minutes=55,
            tags=["gamma"],
        )
    )

    list_response = await async_client.get(f"/api/v1/suggestions/reviews/{review.id}/task-candidates")
    assert list_response.status_code == 200
    list_data = list_response.json()
    assert all("tags" in item for item in list_data)
    by_id = {item["id"]: item for item in list_data}
    assert by_id[pending_id]["tags"] == ["alpha", "beta"]
    assert by_id[accepted_id]["tags"] == ["gamma"]

    accept_response = await async_client.patch(
        f"/api/v1/suggestions/task-candidates/{pending_id}/status?status=accepted"
    )
    assert accept_response.status_code == 200
    accept_data = accept_response.json()
    assert "tags" in accept_data["candidate"]
    assert accept_data["candidate"]["tags"] == ["alpha", "beta"]


@pytest.mark.asyncio
async def test_repository_task_candidate_tags_roundtrip(initialized_db):
    connection = initialized_db.get_connection()
    repository = SuggestionsRepository(connection)
    review = await _seed_review(repository)

    candidate = await repository.create_task_candidate(
        TaskCandidate(
            id=str(uuid4()),
            review_id=review.id,
            text="Roundtrip tags",
            priority=SuggestionTaskPriority.LOW,
            reason_summary="Repository verification",
            tags=["x", "y"],
        )
    )

    fetched = await repository.get_task_candidate_by_id(candidate.id)
    assert fetched is not None
    assert fetched.tags == ["x", "y"]

    listed = await repository.list_task_candidates(review.id)
    listed_candidate = next(item for item in listed if item.id == candidate.id)
    assert listed_candidate.tags == ["x", "y"]