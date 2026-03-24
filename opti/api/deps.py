"""Dependency injection for FastAPI routes."""
from typing import AsyncIterator

from fastapi import Depends

from opti.db.connection import Database, get_database
from opti.domain.tasks.repository import TaskRepository
from opti.domain.tasks.service import TaskService
from opti.domain.calendar.repository import CalendarSlotRepository
from opti.domain.calendar.service import CalendarSlotService
from opti.domain.suggestions.repository import SuggestionRepository
from opti.domain.suggestions.service import SuggestionService
from opti.agents.llm_client import LLMClient
from opti.agents.suggestion_agent import SuggestionAgent


async def get_db() -> AsyncIterator[Database]:
    """Dependency to get database connection."""
    db = get_database()
    try:
        yield db
    finally:
        # Connection is managed globally, don't close here
        pass


async def get_current_user_id() -> str:
    """
    Get current user ID from authentication.
    
    For now, returns placeholder user ID.
    TODO: Implement proper authentication.
    """
    return "placeholder_user_id"


async def get_task_service(db: Database = Depends(get_db)) -> TaskService:
    """Get TaskService instance."""
    repository = TaskRepository(db)
    return TaskService(repository)


async def get_calendar_service(db: Database = Depends(get_db)) -> CalendarSlotService:
    """Get CalendarSlotService instance."""
    repository = CalendarSlotRepository(db)
    return CalendarSlotService(repository)


async def get_suggestion_service(db: Database = Depends(get_db)) -> SuggestionService:
    """Get SuggestionService instance."""
    repository = SuggestionRepository(db)
    return SuggestionService(repository)


async def get_llm_client() -> LLMClient:
    """Get LLMClient instance."""
    return LLMClient()


async def get_suggestion_agent(
    db: Database = Depends(get_db),
) -> SuggestionAgent:
    """Get SuggestionAgent instance."""
    llm_client = LLMClient()
    
    # Create services directly instead of calling dependency functions
    task_repository = TaskRepository(db)
    task_service = TaskService(task_repository)
    
    calendar_repository = CalendarSlotRepository(db)
    calendar_service = CalendarSlotService(calendar_repository)
    
    suggestion_repository = SuggestionRepository(db)
    suggestion_service = SuggestionService(suggestion_repository)
    
    return SuggestionAgent(
        llm_client=llm_client,
        task_service=task_service,
        calendar_service=calendar_service,
        suggestion_service=suggestion_service,
    )
