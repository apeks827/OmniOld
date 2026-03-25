"""API dependencies."""

from typing import AsyncIterator

from fastapi import Depends
import aiosqlite

from opti.core.db import get_db_connection
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.calendar.service import CalendarService
from opti.domains.settings.repository import SettingsRepository
from opti.domains.settings.service import SettingsService
from opti.domains.suggestions.repository import SuggestionRepository
from opti.domains.suggestions.service import SuggestionService
from opti.domains.inbox.repository import InboxRepository
from opti.domains.inbox.service import InboxService
from opti.domains.explanation.repository import ExplanationRepository
from opti.domains.explanation.service import ExplanationService
from opti.core.llm_service import LLMService


async def get_llm_service() -> LLMService:
    """Get LLM service instance."""
    return LLMService()


async def get_task_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection)
) -> TaskRepository:
    """Get task repository instance."""
    return TaskRepository(connection)


async def get_task_service(
    repository: TaskRepository = Depends(get_task_repository)
) -> TaskService:
    """Get task service instance."""
    return TaskService(repository)


async def get_calendar_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection)
) -> CalendarRepository:
    """Get calendar repository instance."""
    return CalendarRepository(connection)


async def get_calendar_service(
    repository: CalendarRepository = Depends(get_calendar_repository)
) -> CalendarService:
    """Get calendar service instance."""
    return CalendarService(repository)


async def get_settings_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection)
) -> SettingsRepository:
    """Get settings repository instance."""
    return SettingsRepository(connection)


async def get_settings_service(
    repository: SettingsRepository = Depends(get_settings_repository)
) -> SettingsService:
    """Get settings service instance."""
    return SettingsService(repository)


async def get_suggestion_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection)
) -> SuggestionRepository:
    """Get suggestion repository instance."""
    return SuggestionRepository(connection)


async def get_suggestion_service(
    repository: SuggestionRepository = Depends(get_suggestion_repository),
    task_service: TaskService = Depends(get_task_service),
    calendar_service: CalendarService = Depends(get_calendar_service),
) -> SuggestionService:
    """Get suggestion service instance."""
    return SuggestionService(repository, task_service, calendar_service)


async def get_inbox_repository(
    connection: aiosqlite.Connection = Depends(get_db_connection)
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
    connection: aiosqlite.Connection = Depends(get_db_connection)
) -> ExplanationRepository:
    """Get explanation repository instance."""
    return ExplanationRepository(connection)


async def get_explanation_service(
    llm_service: LLMService = Depends(get_llm_service),
) -> ExplanationService:
    """Get explanation service instance."""
    return ExplanationService(llm_service)
