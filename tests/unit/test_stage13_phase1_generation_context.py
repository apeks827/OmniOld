"""Focused tests for Stage 13 generation-context honesty cleanup."""

import json
from datetime import date, datetime

import pytest

from opti.domains.suggestions.day_context_service import DayContextService
from opti.domains.suggestions.service import PlanExplanationService
from opti.domains.tasks.models import Task, TaskPriority, TaskStatus


class _DummyRepo:
    connection = None


class _DummyTaskRepo:
    async def list_tasks(self, limit: int = 1000):  # pragma: no cover - not used here
        return []


class _DummyCalendarRepo:
    async def list_slots(
        self, start_date, end_date, limit: int = 100
    ):  # pragma: no cover - not used here
        return []


class _CapturingLLM:
    def __init__(self):
        self.calls = []

    async def generate_suggestions_raw(self, sys_prompt: str, usr_prompt: str) -> str:
        self.calls.append({"sys_prompt": sys_prompt, "usr_prompt": usr_prompt})
        return json.dumps(
            {
                "execution_explanation": {
                    "summary_text": "ok",
                    "primary_bottleneck": "capacity_mismatch",
                    "contributing_factors": [],
                    "evidence_refs": [],
                },
                "adaptation_candidates": [],
                "task_candidates": [],
            }
        )


def _task(title: str, priority: TaskPriority, estimated_duration_minutes: int = 60) -> Task:
    now = datetime(2026, 3, 28, 8, 0)
    return Task(
        id=f"task-{title.lower().replace(' ', '-')}",
        title=title,
        description=None,
        status=TaskStatus.PENDING,
        priority=priority,
        due_date=None,
        completed_at=None,
        created_at=now,
        updated_at=now,
        estimated_duration_minutes=estimated_duration_minutes,
    )


@pytest.mark.asyncio
async def test_try_llm_generation_prefers_day_context_workload_and_omits_untruthful_priority_count():
    llm = _CapturingLLM()
    service = PlanExplanationService(
        suggestions_repo=_DummyRepo(),
        task_repo=_DummyTaskRepo(),
        calendar_repo=_DummyCalendarRepo(),
        llm_service=llm,
    )

    day_context = await DayContextService().assemble_day_context(
        target_date=date(2026, 3, 28),
        current_time=datetime(2026, 3, 28, 10, 0),
        pending_tasks=[
            _task("Urgent thing", TaskPriority.HIGH, 120),
            _task("Normal thing", TaskPriority.MEDIUM, 60),
        ],
        calendar_slots=[],
    )

    metrics = {
        "completion_rate": 0.5,
        "late_tasks": 1,
        "interruptions_count": 0,
        "workload_ratio": 9.99,
    }
    evidence = {
        "pending_tasks": [
            {"id": "a", "title": "Urgent thing", "estimated_duration_minutes": 120},
            {"id": "b", "title": "Normal thing", "estimated_duration_minutes": 60},
        ]
    }

    payload = await service._try_llm_generation(
        review_id="review_2026_03_28",
        target_date="2026-03-28",
        user_language="en",
        metrics=metrics,
        evidence=evidence,
        day_context=day_context,
    )

    assert payload is not None
    assert len(llm.calls) == 1

    user_prompt = llm.calls[0]["usr_prompt"]
    metrics_json = user_prompt.split("Metrics:\n", 1)[1].split("\n\nEvidence:\n", 1)[0]
    evidence_json = user_prompt.split("Evidence:\n", 1)[1].rsplit("\n\nReturn JSON only.", 1)[0]

    prompt_metrics = json.loads(metrics_json)
    prompt_evidence = json.loads(evidence_json)

    assert "workload_ratio" not in prompt_metrics
    assert prompt_evidence["day_context"]["workload_ratio"] == pytest.approx(0.25, rel=0.01)
    assert "high_priority_pending_count" not in prompt_evidence["day_context"]
