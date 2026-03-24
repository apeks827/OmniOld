"""API dependencies."""

from typing import AsyncIterator

from fastapi import Depends
import aiosqlite

from opti.core.db import get_db_connection
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService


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
