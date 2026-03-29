"""Integration tests for Stage 4 grounding improvements."""

from datetime import datetime
from uuid import uuid4

import pytest

from opti.domains.calendar.repository import CalendarRepository
from opti.domains.explanation.service import ExplanationService
from opti.domains.orchestration.materialization import daily_review_materialization_step_factory
from opti.domains.suggestions.models import (
    BottleneckType,
    DailyReview,
    TaskCandidate,
    TaskPriority as SuggestionTaskPriority,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.suggestions.task_candidate_service import TaskCandidateService
from opti.domains.tasks.models import TaskPriority, TaskStatus
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService


async def _set_task_created_at(connection, task_id: str, dt: datetime) -> None:
    await connection.execute(
        "UPDATE tasks SET created_at = ?, updated_at = ? WHERE id = ?",
        (dt.isoformat(), dt.isoformat(), task_id),
    )
    await connection.commit()


@pytest.mark.asyncio
async def test_daily_explanation_grounded_evidence(initialized_db):
    connection = initialized_db.get_connection()
    task_repo = TaskRepository(connection)
    calendar_repo = CalendarRepository(connection)

    target_date = "2026-03-26"
    day_start = datetime.strptime(target_date, "%Y-%m-%d")

    task1 = await task_repo.create_task(
        title="Task 1",
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.HIGH,
        estimated_duration_minutes=60,
    )
    await _set_task_created_at(connection, task1.id, day_start.replace(hour=9, minute=0))

    task2 = await task_repo.create_task(
        title="Task 2",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        estimated_duration_minutes=45,
    )
    await _set_task_created_at(connection, task2.id, day_start.replace(hour=10, minute=0))

    task3 = await task_repo.create_task(
        title="Task 3",
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.LOW,
        estimated_duration_minutes=30,
    )
    await _set_task_created_at(connection, task3.id, day_start.replace(hour=11, minute=0))

    await calendar_repo.create_slot(
        title="Meeting 1",
        start_time=day_start.replace(hour=10, minute=0),
        end_time=day_start.replace(hour=11, minute=0),
    )
    await calendar_repo.create_slot(
        title="Meeting 2",
        start_time=day_start.replace(hour=14, minute=0),
        end_time=day_start.replace(hour=15, minute=30),
    )

    explanation_service = ExplanationService(task_repo=task_repo, calendar_repo=calendar_repo)
    evidence = await explanation_service._gather_day_evidence(target_date)

    assert evidence["planned_tasks"] == 3
    assert evidence["completed_tasks"] == 2
    assert evidence["pending_tasks"] == 1
    assert evidence["calendar_event_count"] == 2
    assert evidence["calendar_total_minutes"] == 150


@pytest.mark.asyncio
async def test_daily_review_materialization_includes_adaptive_proposals(initialized_db):
    connection = initialized_db.get_connection()
    step_fn = await daily_review_materialization_step_factory(connection)

    context = {
        "daily_explanation": {
            "step": "daily_explanation",
            "day_key": "2026-03-26",
            "bottleneck": "capacity_mismatch",
            "narrative": "Some narrative about the day.",
            "adaptation_vector": ["some", "adaptations"],
        },
        "adaptive_suggestions": {
            "step": "adaptive_suggestions",
            "proposal_summaries": [
                "Schedule a 1-hour buffer block",
                "Reduce tomorrow's scope by focusing on top 3 priority tasks",
                "Create a min viable version of the report",
            ],
        },
    }

    result = await step_fn(str(uuid4()), "day:2026-03-26", context)
    assert result["step"] == "daily_review_materialization"

    repo = SuggestionsRepository(connection)
    review = await repo.get_daily_review_by_date("2026-03-26")

    assert review is not None
    assert "Proposals:" in review.summary_text
    assert "Schedule a 1-hour buffer block" in review.summary_text
    assert "Reduce tomorrow's scope" in review.summary_text
    assert "Create a min viable version" in review.summary_text


@pytest.mark.asyncio
async def test_task_candidate_duration_persistence(initialized_db):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_repo = TaskRepository(connection)
    from opti.core.llm_service import LLMService
    from opti.domains.suggestions.enrichment import TaskEnrichmentService
    enrichment_service = TaskEnrichmentService(LLMService())
    candidate_service = TaskCandidateService(suggestions_repo, TaskService(task_repo), enrichment_service)

    review = await suggestions_repo.create_daily_review(
        DailyReview(
            id=str(uuid4()),
            date="2026-03-26",
            summary_text="Test review",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    candidate = await suggestions_repo.create_task_candidate(
        TaskCandidate(
            id=str(uuid4()),
            review_id=review.id,
            text="Test task from candidate",
            priority=SuggestionTaskPriority.HIGH,
            reason_summary="Generated from daily review",
            estimated_duration_minutes=90,
        )
    )

    result = await candidate_service.accept_and_materialize(candidate.id)

    created_task = await task_repo.get_task_by_id(result.task_id)
    assert created_task.estimated_duration_minutes == 90

    updated_candidate = await suggestions_repo.get_task_candidate_by_id(candidate.id)
    assert updated_candidate.materialized_task_id == created_task.id
    assert updated_candidate.estimated_duration_minutes == 90


@pytest.mark.asyncio
async def test_multiple_task_candidate_durations_roundtrip(initialized_db):
    connection = initialized_db.get_connection()
    suggestions_repo = SuggestionsRepository(connection)
    task_repo = TaskRepository(connection)
    from opti.core.llm_service import LLMService
    from opti.domains.suggestions.enrichment import TaskEnrichmentService
    enrichment_service = TaskEnrichmentService(LLMService())
    candidate_service = TaskCandidateService(suggestions_repo, TaskService(task_repo), enrichment_service)

    review = await suggestions_repo.create_daily_review(
        DailyReview(
            id=str(uuid4()),
            date="2026-03-27",
            summary_text="Test review",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    for title, duration in [("Short task", 15), ("Medium task", 60), ("Long task", 120)]:
        candidate = await suggestions_repo.create_task_candidate(
            TaskCandidate(
                id=str(uuid4()),
                review_id=review.id,
                text=title,
                priority=SuggestionTaskPriority.MEDIUM,
                reason_summary="Generated from daily review",
                estimated_duration_minutes=duration,
            )
        )

        result = await candidate_service.accept_and_materialize(candidate.id)
        created_task = await task_repo.get_task_by_id(result.task_id)
        assert created_task.estimated_duration_minutes == duration

        updated_candidate = await suggestions_repo.get_task_candidate_by_id(candidate.id)
        assert updated_candidate.materialized_task_id == created_task.id
        assert updated_candidate.estimated_duration_minutes == duration


@pytest.mark.asyncio
async def test_daily_explanation_grounded_evidence_uses_orchestration_counts(initialized_db):
    connection = initialized_db.get_connection()
    task_repo = TaskRepository(connection)
    calendar_repo = CalendarRepository(connection)
    explanation_service = ExplanationService(task_repo=task_repo, calendar_repo=calendar_repo)

    evidence = await explanation_service._gather_day_evidence(
        "2026-03-26",
        orchestration_context={
            "inbox_batch": {
                "processed_count": 4,
                "materialized_summary": "Processed 4 inbox items",
            },
            "task_scoring": {
                "scored_count": 7,
                "top_scoring_tasks": [{"id": "t1", "score": 0.9, "reason": "High priority"}],
            },
        },
    )

    assert evidence["inbox_materialized_count"] == 4
    assert evidence["scored_task_count"] == 7
    assert evidence["top_task_score"] == 0.9
