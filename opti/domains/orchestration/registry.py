"""Simple orchestration step registry."""

import logging
from typing import Callable, Awaitable, Dict, Any, List
import aiosqlite

from opti.domains.inbox.repository import InboxRepository
from opti.domains.inbox.service import InboxService
from opti.domains.inbox.models import InboxItemStatus

from opti.domains.explanation.service import ExplanationService
from opti.domains.tasks.service import TaskService
from opti.domains.tasks.repository import TaskRepository
from opti.domains.suggestions.service import PlanExplanationService
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.calendar.repository import CalendarRepository

logger = logging.getLogger(__name__)

StepFunction = Callable[[str, str, Dict[str, Any]], Awaitable[Dict[str, Any]]]


class StepRegistry:
    """Simple step registry for orchestration steps."""

    def __init__(self) -> None:
        self._steps: Dict[str, StepFunction] = {}

    def register(self, name: str, fn: StepFunction) -> None:
        self._steps[name] = fn

    def get(self, name: str) -> StepFunction | None:
        return self._steps.get(name)

    def as_dict(self) -> Dict[str, StepFunction]:
        return dict(self._steps)


def _get_date_str_from_scope(scope_key: str) -> str:
    """Extract date string from scope key (e.g., 'day:2026-03-26' -> '2026-03-26')."""
    if ":" in scope_key:
        return scope_key.split(":", 1)[1]
    return scope_key


async def inbox_batch_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the inbox_batch orchestration step.
    """
    repo = InboxRepository(connection)
    inbox_service = InboxService(repo)

    async def inbox_batch(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        items, total = await inbox_service.list_items(limit=1000)
        candidates = [
            item for item in items
            if item.status in {InboxItemStatus.CAPTURED, InboxItemStatus.FAILED}
        ]

        processed = 0
        failed = 0

        for item in candidates:
            try:
                await inbox_service.enrich_item(item.id)
                processed += 1
            except Exception as e:
                logger.error("inbox_batch failed for item %s: %s", item.id, e, exc_info=True)
                failed += 1

        skipped = max(total - len(candidates), 0)

        return {
            "step": "inbox_batch",
            "processed": processed,
            "failed": failed,
            "skipped": skipped,
            "total_items": total,
        }

    return inbox_batch


async def daily_explanation_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the daily_explanation orchestration step.
    Wraps explanation_service.explain_day_execution().
    """
    explanation_service = ExplanationService()

    async def daily_explanation(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        date_str = context.get("date_str") or _get_date_str_from_scope(scope_key)
        explanation = await explanation_service.explain_day_execution(date_str)
        
        return {
            "step": "daily_explanation",
            "day_key": explanation.day_key,
            "primary_bottleneck": explanation.primary_bottleneck.value,
            "summary": explanation.summary_text,
        }

    return daily_explanation


async def task_scoring_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the task_scoring orchestration step.
    Wraps task_service.get_pending_tasks_scored().
    """
    task_repo = TaskRepository(connection)
    task_service = TaskService(task_repo)

    async def task_scoring(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        scored_tasks = await task_service.get_pending_tasks_scored(limit=50)
        
        return {
            "step": "task_scoring",
            "tasks_scored_count": len(scored_tasks),
            "top_task_id": scored_tasks[0][0].id if scored_tasks else None,
            "top_task_score": scored_tasks[0][1] if scored_tasks else None,
        }

    return task_scoring


async def adaptive_suggestions_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the adaptive_suggestions orchestration step.
    Wraps suggestions_service.generate_for_review().
    """
    suggestions_repo = SuggestionsRepository(connection)
    task_repo = TaskRepository(connection)
    calendar_repo = CalendarRepository(connection)
    suggestions_service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)

    async def adaptive_suggestions(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        date_str = context.get("date_str") or _get_date_str_from_scope(scope_key)
        payload = await suggestions_service.generate_for_review(date_str)
        
        return {
            "step": "adaptive_suggestions",
            "adaptation_candidates_count": len(payload.adaptation_candidates),
            "task_candidates_count": len(payload.task_candidates),
            "primary_bottleneck": payload.execution_explanation.primary_bottleneck.value,
        }

    return adaptive_suggestions


async def build_default_registry(connection: aiosqlite.Connection) -> StepRegistry:
    registry = StepRegistry()
    registry.register("inbox_batch", await inbox_batch_step_factory(connection))
    registry.register("daily_explanation", await daily_explanation_step_factory(connection))
    registry.register("task_scoring", await task_scoring_step_factory(connection))
    registry.register("adaptive_suggestions", await adaptive_suggestions_step_factory(connection))
    return registry
