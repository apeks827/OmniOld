"""Integration tests for reduce_scope adaptation candidate LLM-driven materialization."""

from datetime import datetime
from unittest.mock import AsyncMock, patch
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
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.models import TaskPriority
from opti.domains.tasks.repository import TaskRepository


@pytest.mark.asyncio
async def test_accepting_reduce_scope_candidate_materializes_subtasks_via_llm(async_client: AsyncClient):
    """Accepting a reduce_scope candidate should call LLM and create 2-3 real subtasks."""
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-26",
            summary_text="Перегрузка задач",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.REDUCE_SCOPE,
            target_ref=None,
            proposed_change="Разбить большую задачу на подзадачи",
            reason_summary="Слишком много работы в одной задаче",
            status=SuggestionStatus.PENDING,
            action_spec=None,
        )
    )

    mock_llm_response = """
    {
        "subtasks": [
            {"title": "Подготовить черновик отчёта", "description": "Первая версия без деталей", "estimated_duration_minutes": 45},
            {"title": "Собрать данные для отчёта", "description": "Метрики и графики", "estimated_duration_minutes": 60},
            {"title": "Финализировать отчёт", "description": null, "estimated_duration_minutes": 30}
        ]
    }
    """

    with patch("opti.core.llm_service.LLMService._chat_json", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = mock_llm_response

        response = await async_client.patch(
            f"/api/v1/suggestions/adaptation-candidates/{candidate_id}/status?status=accepted"
        )

    assert response.status_code == 200
    data = response.json()
    assert data["mutation_applied"] is True
    assert data["applied_entity_type"] == "task_bundle"
    assert data["applied_entity_id"] is not None
    assert data["candidate"]["status"] == "accepted"
    assert data["candidate"]["applied_entity_type"] == "task_bundle"
    assert data["candidate"]["applied_at"] is not None

    applied_result = data["applied_result"]
    assert "subtasks" in applied_result
    assert len(applied_result["subtasks"]) == 3
    assert applied_result["decomposition_count"] == 3
    assert applied_result["subtask_ids"] is not None
    assert len(applied_result["subtask_ids"]) == 3

    # Verify real tasks were created
    task_repo = TaskRepository(get_db().get_connection())
    for subtask_id in applied_result["subtask_ids"]:
        task = await task_repo.get_task_by_id(subtask_id)
        assert task is not None
        assert task.priority == TaskPriority.MEDIUM

    first_task = await task_repo.get_task_by_id(applied_result["subtask_ids"][0])
    assert first_task.title == "Подготовить черновик отчёта"
    assert first_task.description == "Первая версия без деталей"
    assert first_task.estimated_duration_minutes == 45

    second_task = await task_repo.get_task_by_id(applied_result["subtask_ids"][1])
    assert second_task.estimated_duration_minutes == 60

    third_task = await task_repo.get_task_by_id(applied_result["subtask_ids"][2])
    assert third_task.title == "Финализировать отчёт"
    assert third_task.description is None
    assert third_task.estimated_duration_minutes == 30


@pytest.mark.asyncio
async def test_reduce_scope_materialization_inherits_priority_from_source_task(async_client: AsyncClient):
    """Subtasks should inherit priority and due_date from the source task if available."""
    task_repo = TaskRepository(get_db().get_connection())
    source_task = await task_repo.create_task(
        title="Большая задача",
        description="Слишком много работы",
        priority=TaskPriority.HIGH,
        due_date=datetime(2026, 3, 30, 12, 0, 0),
    )

    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-26",
            summary_text="Перегрузка",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.REDUCE_SCOPE,
            target_ref=source_task.id,
            proposed_change="Разбить задачу на части",
            reason_summary="Слишком большая",
            status=SuggestionStatus.PENDING,
            action_spec=None,
        )
    )

    mock_llm_response = """
    {
        "subtasks": [
            {"title": "Часть 1", "description": "Первая часть"},
            {"title": "Часть 2", "description": "Вторая часть"}
        ]
    }
    """

    with patch("opti.core.llm_service.LLMService._chat_json", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = mock_llm_response

        response = await async_client.patch(
            f"/api/v1/suggestions/adaptation-candidates/{candidate_id}/status?status=accepted"
        )

    assert response.status_code == 200
    data = response.json()
    applied_result = data["applied_result"]

    for subtask_id in applied_result["subtask_ids"]:
        task = await task_repo.get_task_by_id(subtask_id)
        assert task.priority == TaskPriority.HIGH
        assert task.due_date == datetime(2026, 3, 30, 12, 0, 0)


@pytest.mark.asyncio
async def test_reduce_scope_materialization_is_idempotent(async_client: AsyncClient):
    """Re-accepting a reduce_scope candidate should not create duplicate subtasks."""
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-26",
            summary_text="Перегрузка",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.REDUCE_SCOPE,
            target_ref=None,
            proposed_change="Разбить задачу",
            reason_summary="Перегрузка",
            status=SuggestionStatus.PENDING,
            action_spec=None,
        )
    )

    mock_llm_response = """
    {
        "subtasks": [
            {"title": "Подзадача 1", "description": null},
            {"title": "Подзадача 2", "description": null}
        ]
    }
    """

    with patch("opti.core.llm_service.LLMService._chat_json", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = mock_llm_response

        first_response = await async_client.patch(
            f"/api/v1/suggestions/adaptation-candidates/{candidate_id}/status?status=accepted"
        )
        second_response = await async_client.patch(
            f"/api/v1/suggestions/adaptation-candidates/{candidate_id}/status?status=accepted"
        )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["mutation_applied"] is True
    assert second_data["mutation_applied"] is False
    assert second_data["applied_entity_id"] == first_data["applied_entity_id"]
    assert second_data["applied_result"]["subtask_ids"] == first_data["applied_result"]["subtask_ids"]


@pytest.mark.asyncio
async def test_reduce_scope_materialization_fails_when_llm_unavailable(async_client: AsyncClient):
    """Reduce_scope materialization should fail clearly when LLM is unavailable."""
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-26",
            summary_text="Перегрузка",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.REDUCE_SCOPE,
            target_ref=None,
            proposed_change="Разбить задачу",
            reason_summary="Перегрузка",
            status=SuggestionStatus.PENDING,
            action_spec=None,
        )
    )

    with patch("opti.core.llm_service.LLMService._chat_json", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = None

        response = await async_client.patch(
            f"/api/v1/suggestions/adaptation-candidates/{candidate_id}/status?status=accepted"
        )

    assert response.status_code == 409
    assert "task decomposition is unavailable" in response.json()["detail"]


@pytest.mark.asyncio
async def test_reduce_scope_materialization_fails_when_llm_returns_invalid_json(async_client: AsyncClient):
    """Reduce_scope materialization should fail clearly when LLM returns invalid JSON."""
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-26",
            summary_text="Перегрузка",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.REDUCE_SCOPE,
            target_ref=None,
            proposed_change="Разбить задачу",
            reason_summary="Перегрузка",
            status=SuggestionStatus.PENDING,
            action_spec=None,
        )
    )

    with patch("opti.core.llm_service.LLMService._chat_json", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "not valid json at all"

        response = await async_client.patch(
            f"/api/v1/suggestions/adaptation-candidates/{candidate_id}/status?status=accepted"
        )

    assert response.status_code == 409
    assert "invalid decomposition JSON" in response.json()["detail"]


@pytest.mark.asyncio
async def test_reduce_scope_materialization_fails_when_llm_returns_wrong_subtask_count(async_client: AsyncClient):
    """Reduce_scope materialization should fail when LLM returns <2 or >3 subtasks."""
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-26",
            summary_text="Перегрузка",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.REDUCE_SCOPE,
            target_ref=None,
            proposed_change="Разбить задачу",
            reason_summary="Перегрузка",
            status=SuggestionStatus.PENDING,
            action_spec=None,
        )
    )

    mock_llm_response = """
    {
        "subtasks": [
            {"title": "Единственная подзадача", "description": null}
        ]
    }
    """

    with patch("opti.core.llm_service.LLMService._chat_json", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = mock_llm_response

        response = await async_client.patch(
            f"/api/v1/suggestions/adaptation-candidates/{candidate_id}/status?status=accepted"
        )

    assert response.status_code == 409
    assert "must produce 2-3 subtasks" in response.json()["detail"]


@pytest.mark.asyncio
async def test_reduce_scope_candidate_exposes_can_accept_true(async_client: AsyncClient):
    """Reduce_scope candidates should now expose can_accept=True in list/get endpoints."""
    repository = SuggestionsRepository(get_db().get_connection())
    review_id = str(uuid4())

    await repository.create_daily_review(
        DailyReview(
            id=review_id,
            date="2026-03-26",
            summary_text="Перегрузка",
            primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
            contributing_factors=[],
            evidence_refs=[],
        )
    )

    candidate_id = str(uuid4())
    await repository.create_adaptation_candidate(
        AdaptationCandidate(
            id=candidate_id,
            review_id=review_id,
            candidate_kind=CandidateKind.REDUCE_SCOPE,
            target_ref=None,
            proposed_change="Разбить задачу",
            reason_summary="Перегрузка",
            status=SuggestionStatus.PENDING,
            action_spec=None,
        )
    )

    response = await async_client.get(
        f"/api/v1/suggestions/reviews/{review_id}/adaptation-candidates"
    )

    assert response.status_code == 200
    candidates = response.json()
    assert len(candidates) == 1
    assert candidates[0]["can_accept"] is True
    assert candidates[0]["candidate_kind"] == "reduce_scope"
    assert candidates[0]["action_spec"] is None
