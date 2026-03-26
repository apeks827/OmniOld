"""Simple orchestration step registry."""

import logging
from typing import Callable, Awaitable, Dict, Any
import aiosqlite

from opti.domains.inbox.repository import InboxRepository
from opti.domains.inbox.service import InboxService
from opti.domains.inbox.models import InboxItemStatus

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


async def inbox_batch_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the inbox_batch orchestration step.

    Since InboxService.batch_process() does not currently exist in the codebase,
    this wrapper implements the intended batch processing behavior:
    - list captured/failed inbox items
    - enrich them one by one using existing InboxService.enrich_item()
    - return a structured summary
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
        skipped = 0
        failed = 0

        for item in candidates:
            try:
                # Idempotency: enrich_item already checks status and skips non-rerunnable states.
                await inbox_service.enrich_item(item.id)
                processed += 1
            except Exception as e:
                logger.error("inbox_batch failed for item %s: %s", item.id, e, exc_info=True)
                failed += 1

        skipped = max(total - len(candidates), 0)

        return {
            "step": "inbox_batch",
            "run_id": run_id,
            "scope_key": scope_key,
            "items_total": total,
            "items_candidates": len(candidates),
            "processed": processed,
            "failed": failed,
            "skipped": skipped,
        }

    return inbox_batch


async def build_default_registry(connection: aiosqlite.Connection) -> StepRegistry:
    registry = StepRegistry()
    registry.register("inbox_batch", await inbox_batch_step_factory(connection))
    return registry
