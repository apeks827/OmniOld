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
from opti.domains.orchestration.materialization import daily_review_materialization_step_factory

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
    
    Stage 3 contract:
    Output: {step, processed_count, materialized_task_ids, materialized_summary}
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
        enriched_ids = []

        for item in candidates:
            try:
                enriched_item = await inbox_service.enrich_item(item.id)
                processed += 1
                # Track enriched item IDs for downstream steps
                if enriched_item.status in {InboxItemStatus.ENRICHED, InboxItemStatus.AUTO_MATERIALIZED, InboxItemStatus.MATERIALIZED}:
                    enriched_ids.append(item.id)
            except Exception as e:
                logger.error("inbox_batch failed for item %s: %s", item.id, e, exc_info=True)
                failed += 1

        skipped = max(total - len(candidates), 0)
        
        summary = f"Processed {processed} inbox items, {failed} failed, {skipped} skipped."

        return {
            "step": "inbox_batch",
            "processed_count": processed,
            "failed_count": failed,
            "skipped_count": skipped,
            "total_items": total,
            "materialized_task_ids": enriched_ids,  # IDs of enriched/materialized items
            "materialized_summary": summary,
        }

    return inbox_batch


async def daily_explanation_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the daily_explanation orchestration step.
    Wraps explanation_service.explain_day_execution().
    """
    task_repo = TaskRepository(connection)
    calendar_repo = CalendarRepository(connection)
    explanation_service = ExplanationService(task_repo=task_repo, calendar_repo=calendar_repo)

    async def daily_explanation(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        # Extract date from scope_key, never from context["date_str"]
        # This prevents pollution from invalid CLI arguments or metadata
        date_str = _get_date_str_from_scope(scope_key)
        
        # Pass orchestration context to explanation service
        explanation = await explanation_service.explain_day_execution(date_str, orchestration_context=context)
        
        return {
            "step": "daily_explanation",
            "day_key": explanation.day_key,
            "bottleneck": explanation.primary_bottleneck.value,
            "narrative": explanation.summary_text,
            "adaptation_vector": explanation.adaptation_suggestions,
        }

    return daily_explanation


async def task_scoring_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the task_scoring orchestration step.
    Wraps task_service.get_pending_tasks_scored().
    
    Stage 3 contract:
    Output: {step, scored_count, top_scoring_tasks: [{id, score, reason}]}
    """
    task_repo = TaskRepository(connection)
    task_service = TaskService(task_repo)

    async def task_scoring(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        # Potentially filter or prioritize based on inbox_batch results in context
        inbox_data = context.get('inbox_batch', {})
        # TODO: In future, use materialized_task_ids to prioritize recently materialized tasks
        
        scored_tasks = await task_service.get_pending_tasks_scored(limit=50)
        
        top_scoring_tasks = []
        for task, score in scored_tasks[:5]:  # Top 5 tasks
            # Generate a simple deterministic reason based on score
            if score > 0.8:
                reason = "High priority and urgency"
            elif score > 0.6:
                reason = "Moderate priority with approaching deadline"
            else:
                reason = "Standard pending task"
            
            top_scoring_tasks.append({
                "id": task.id,
                "score": float(score),
                "reason": reason
            })
        
        return {
            "step": "task_scoring",
            "scored_count": len(scored_tasks),
            "top_scoring_tasks": top_scoring_tasks,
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
        # Extract date from scope_key, never from context["date_str"]
        date_str = _get_date_str_from_scope(scope_key)
        payload = await suggestions_service.generate_for_review(date_str, orchestration_run_id=run_id)
        
        proposal_summaries = [
            candidate.get("proposed_change", "")
            for candidate in payload.adaptation_candidates
            if candidate.get("proposed_change")
        ]
        proposal_summaries.extend(
            task_candidate.get("text", "")
            for task_candidate in payload.task_candidates
            if task_candidate.get("text")
        )
        
        return {
            "step": "adaptive_suggestions",
            "adaptation_candidates_count": len(payload.adaptation_candidates),
            "task_candidates_count": len(payload.task_candidates),
            "primary_bottleneck": payload.execution_explanation.primary_bottleneck.value,
            "proposal_summaries": proposal_summaries[:3],
        }

    return adaptive_suggestions


async def build_default_registry(connection: aiosqlite.Connection) -> StepRegistry:
    from opti.domains.notifications.orchestration_steps import (
        morning_brief_build_step_factory,
        notification_delivery_step_factory,
    )
    from opti.domains.sync.orchestration_steps import (
        ios_calendar_sync_step_factory,
        ios_reminders_sync_step_factory,
    )
    
    registry = StepRegistry()
    registry.register("ios_calendar_sync", await ios_calendar_sync_step_factory(connection))
    registry.register("ios_reminders_sync", await ios_reminders_sync_step_factory(connection))
    registry.register("inbox_batch", await inbox_batch_step_factory(connection))
    registry.register("daily_explanation", await daily_explanation_step_factory(connection))
    registry.register("task_scoring", await task_scoring_step_factory(connection))
    registry.register("adaptive_suggestions", await adaptive_suggestions_step_factory(connection))
    registry.register("daily_review_materialization", await daily_review_materialization_step_factory(connection))
    registry.register("morning_brief_build", await morning_brief_build_step_factory(connection))
    registry.register("notification_delivery", await notification_delivery_step_factory(connection))
    return registry
