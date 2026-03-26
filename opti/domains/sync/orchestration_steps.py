"""Orchestration steps for iOS sync."""

import logging
from typing import Dict, Any, Callable, Awaitable

import aiosqlite

from opti.domains.sync.repository import SyncRepository
from opti.domains.sync.service import SyncService
from opti.domains.sync.models import ServiceType, SyncType
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.inbox.repository import InboxRepository

logger = logging.getLogger(__name__)

StepFunction = Callable[[str, str, Dict[str, Any]], Awaitable[Dict[str, Any]]]


async def ios_calendar_sync_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the ios_calendar_sync orchestration step.
    
    Syncs Apple Calendar events with Opti calendar_slots.
    """
    sync_repo = SyncRepository(connection)
    calendar_repo = CalendarRepository(connection)
    inbox_repo = InboxRepository(connection)
    sync_service = SyncService(sync_repo, calendar_repo, inbox_repo)

    async def ios_calendar_sync(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Apple Calendar sync."""
        try:
            # Check if sync is configured
            config = await sync_repo.get_config(ServiceType.APPLE_CALENDAR)
            if not config or not config.enabled:
                logger.info("Apple Calendar sync not configured or disabled, skipping")
                return {
                    "step": "ios_calendar_sync",
                    "status": "skipped",
                    "reason": "not_configured_or_disabled",
                }

            # Execute sync
            result = await sync_service.sync_calendar(
                sync_type=SyncType.SCHEDULED,
                correlation_id=run_id,
            )

            return {
                "step": "ios_calendar_sync",
                "status": result["status"],
                "sync_id": result["sync_id"],
                "events_fetched": result.get("result", {}).get("events_fetched", 0),
                "events_imported": result.get("result", {}).get("events_imported", 0),
                "events_skipped": result.get("result", {}).get("events_skipped", 0),
                "duration_seconds": result.get("duration_seconds", 0),
            }
        except Exception as e:
            logger.error("iOS calendar sync step failed: %s", e, exc_info=True)
            return {
                "step": "ios_calendar_sync",
                "status": "failed",
                "error": str(e),
            }

    return ios_calendar_sync


async def ios_reminders_sync_step_factory(connection: aiosqlite.Connection) -> StepFunction:
    """
    Create the ios_reminders_sync orchestration step.
    
    Syncs Apple Reminders with Opti inbox_items.
    """
    sync_repo = SyncRepository(connection)
    calendar_repo = CalendarRepository(connection)
    inbox_repo = InboxRepository(connection)
    sync_service = SyncService(sync_repo, calendar_repo, inbox_repo)

    async def ios_reminders_sync(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Apple Reminders sync."""
        try:
            # Check if sync is configured
            config = await sync_repo.get_config(ServiceType.APPLE_REMINDERS)
            if not config or not config.enabled:
                logger.info("Apple Reminders sync not configured or disabled, skipping")
                return {
                    "step": "ios_reminders_sync",
                    "status": "skipped",
                    "reason": "not_configured_or_disabled",
                }

            # Execute sync
            result = await sync_service.sync_reminders(
                sync_type=SyncType.SCHEDULED,
                correlation_id=run_id,
            )

            return {
                "step": "ios_reminders_sync",
                "status": result["status"],
                "sync_id": result["sync_id"],
                "reminders_fetched": result.get("result", {}).get("reminders_fetched", 0),
                "reminders_imported": result.get("result", {}).get("reminders_imported", 0),
                "reminders_skipped": result.get("result", {}).get("reminders_skipped", 0),
                "duration_seconds": result.get("duration_seconds", 0),
            }
        except Exception as e:
            logger.error("iOS reminders sync step failed: %s", e, exc_info=True)
            return {
                "step": "ios_reminders_sync",
                "status": "failed",
                "error": str(e),
            }

    return ios_reminders_sync
