"""API dependencies."""

from __future__ import annotations

import aiosqlite
from fastapi import Depends, Request

from opti.api.auth import require_telegram_auth
from opti.core.config import get_settings
from opti.core.db import get_db_connection
from opti.core.llm_service import LLMService
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.calendar.service import CalendarService
from opti.domains.error_events.repository import ErrorEventRepository
from opti.domains.error_events.service import ErrorEventService
from opti.domains.explanation.repository import ExplanationRepository
from opti.domains.explanation.service import ExplanationService
from opti.domains.inbox.repository import InboxRepository
from opti.domains.inbox.service import InboxService
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.settings.repository import SettingsRepository
from opti.domains.settings.service import SettingsService
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.suggestions.service import PlanExplanationService
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService

LOCAL_DEV_BYPASS_HOSTS = {
    "127.0.0.1",
    "::1",
    "localhost",
    "192.168.1.58",
}


def is_local_dev_bypass_enabled() -> bool:
    """Return whether explicit local auth bypass is enabled."""
    return get_settings().local_dev_bypass_enabled


def is_from_allowed_address(request: Request) -> bool:
    """Check whether request client host is allowed for local bypass."""
    client_host = request.client.host if request.client else None
    return bool(client_host and client_host in LOCAL_DEV_BYPASS_HOSTS)


def require_auth_or_local_bypass(request: Request) -> dict[str, object]:
    """Require Telegram auth unless explicit local bypass is enabled for allowed hosts."""
    if is_local_dev_bypass_enabled() and is_from_allowed_address(request):
        return {"user_id": "local_dev_bypass", "is_local_bypass": True}
    return require_telegram_auth(request)


async def get_llm_service() -> LLMService:
    """Get LLM service instance."""
    return LLMService()


async def get_task_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection),
) -> TaskRepository:
    """Get task repository instance."""
    return TaskRepository(connection)


async def get_task_service(
    repository: TaskRepository = Depends(get_task_repository),
) -> TaskService:
    """Get task service instance."""
    return TaskService(repository)


async def get_calendar_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection),
) -> CalendarRepository:
    """Get calendar repository instance."""
    return CalendarRepository(connection)


async def get_calendar_service(
    repository: CalendarRepository = Depends(get_calendar_repository),
) -> CalendarService:
    """Get calendar service instance."""
    return CalendarService(repository)


async def get_settings_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection),
) -> SettingsRepository:
    """Get settings repository instance."""
    return SettingsRepository(connection)


async def get_settings_service(
    repository: SettingsRepository = Depends(get_settings_repository),
) -> SettingsService:
    """Get settings service instance."""
    return SettingsService(repository)


async def get_suggestion_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection),
) -> SuggestionsRepository:
    """Get suggestion repository instance."""
    return SuggestionsRepository(connection)


async def get_suggestion_service(
    repository: SuggestionsRepository = Depends(get_suggestion_repository),
    task_repo: TaskRepository = Depends(get_task_repository),
    calendar_repo: CalendarRepository = Depends(get_calendar_repository),
    llm_service: LLMService = Depends(get_llm_service),
) -> PlanExplanationService:
    """Get suggestion service instance (PlanExplanationService)."""
    return PlanExplanationService(repository, task_repo, calendar_repo, llm_service)


async def get_inbox_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection),
) -> InboxRepository:
    """Get inbox repository instance."""
    return InboxRepository(connection)


async def get_inbox_service(
    repository: InboxRepository = Depends(get_inbox_repository),
    llm_service: LLMService = Depends(get_llm_service),
) -> InboxService:
    """Get inbox service instance."""
    return InboxService(repository, llm_service)


async def get_explanation_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection),
) -> ExplanationRepository:
    """Get explanation repository instance."""
    return ExplanationRepository(connection)


async def get_explanation_service(
    llm_service: LLMService = Depends(get_llm_service),
    task_repo: TaskRepository = Depends(get_task_repository),
    calendar_repo: CalendarRepository = Depends(get_calendar_repository),
) -> ExplanationService:
    """Get explanation service instance."""
    return ExplanationService(llm_service, task_repo, calendar_repo)


async def get_orchestration_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection),
) -> OrchestrationRepository:
    """Get orchestration repository instance."""
    return OrchestrationRepository(connection)


async def get_error_event_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection),
) -> ErrorEventRepository:
    """Get error event repository instance."""
    return ErrorEventRepository(connection)


async def get_error_event_service(
    repository: ErrorEventRepository = Depends(get_error_event_repository),
) -> ErrorEventService:
    """Get error event service instance."""
    return ErrorEventService(repository)


async def get_orchestration_service(
    repository: OrchestrationRepository = Depends(get_orchestration_repository),
    error_event_service: ErrorEventService = Depends(get_error_event_service),
    connection: aiosqlite.Connection = Depends(get_db_connection),
):
    """Get orchestration service with registry."""
    from opti.domains.orchestration.registry import build_default_registry
    from opti.domains.orchestration.service import OrchestrationService

    registry = await build_default_registry(connection)
    return OrchestrationService(repository, registry.as_dict(), error_event_service)
