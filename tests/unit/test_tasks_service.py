"""Unit tests for Tasks service layer."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

from opti.domains.tasks.service import TaskService
from opti.domains.tasks.models import Task, TaskStatus, TaskPriority
from opti.core.errors import NotFoundError, ValidationError


@pytest.fixture
def mock_repository():
    """Create a mock repository."""
    return AsyncMock()


@pytest.fixture
def task_service(mock_repository):
    """Create a task service with mock repository."""
    return TaskService(repository=mock_repository)


@pytest.mark.asyncio
async def test_get_tasks_success(task_service, mock_repository):
    """Test successful get_tasks call."""
    # Setup mock
    mock_tasks = [
        Task(
            id="1",
            title="Task 1",
            description=None,
            status=TaskStatus.PENDING,
            priority=TaskPriority.MEDIUM,
            due_date=None,
            completed_at=None,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    ]
    mock_repository.list_tasks.return_value = mock_tasks  # Just the list, not tuple
    mock_repository.count_tasks.return_value = 1
    
    # Execute
    tasks, total = await task_service.get_tasks()
    
    # Verify
    assert len(tasks) == 1
    assert tasks[0].title == "Task 1"
    assert total == 1
    mock_repository.list_tasks.assert_called_once_with(None, 100, 0)
    mock_repository.count_tasks.assert_called_once_with(None)


@pytest.mark.asyncio
async def test_get_tasks_with_filters(task_service, mock_repository):
    """Test get_tasks with status filter."""
    # Setup mock
    mock_tasks = []
    mock_repository.list_tasks.return_value = mock_tasks  # Just the list
    mock_repository.count_tasks.return_value = 0
    
    # Execute
    tasks, total = await task_service.get_tasks(
        status=TaskStatus.COMPLETED,
        limit=50,
        offset=10
    )
    
    # Verify
    assert tasks == []
    assert total == 0
    mock_repository.list_tasks.assert_called_once_with(
        TaskStatus.COMPLETED, 50, 10
    )
    mock_repository.count_tasks.assert_called_once_with(TaskStatus.COMPLETED)


@pytest.mark.asyncio
async def test_get_tasks_validation_error(task_service, mock_repository):
    """Test get_tasks validation errors."""
    # Test invalid limit
    with pytest.raises(ValidationError) as exc_info:
        await task_service.get_tasks(limit=0)
    assert "Limit must be between 1 and 1000" in str(exc_info.value)
    
    # Test invalid offset
    with pytest.raises(ValidationError) as exc_info:
        await task_service.get_tasks(offset=-1)
    assert "Offset cannot be negative" in str(exc_info.value)
    
    # Test limit too high
    with pytest.raises(ValidationError) as exc_info:
        await task_service.get_tasks(limit=1001)
    assert "Limit must be between 1 and 1000" in str(exc_info.value)


@pytest.mark.asyncio
async def test_get_task_success(task_service, mock_repository):
    """Test successful get_task call."""
    # Setup mock
    expected_task = Task(
        id="test-id",
        title="Test Task",
        description=None,
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        due_date=None,
        completed_at=None,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    mock_repository.get_task_by_id.return_value = expected_task
    
    # Execute
    result = await task_service.get_task("test-id")
    
    # Verify
    assert result == expected_task
    mock_repository.get_task_by_id.assert_called_once_with("test-id")


@pytest.mark.asyncio
async def test_get_task_not_found(task_service, mock_repository):
    """Test get_task with non-existent ID."""
    # Setup mock
    mock_repository.get_task_by_id.side_effect = NotFoundError(
        "Task not found", {"task_id": "nonexistent"}
    )
    
    # Execute & Verify
    with pytest.raises(NotFoundError) as exc_info:
        await task_service.get_task("nonexistent")
    assert "Task not found" in str(exc_info.value)
    mock_repository.get_task_by_id.assert_called_once_with("nonexistent")


@pytest.mark.asyncio
async def test_get_task_empty_id(task_service, mock_repository):
    """Test get_task with empty ID."""
    # Execute & Verify
    with pytest.raises(ValidationError) as exc_info:
        await task_service.get_task("")
    assert "Task ID cannot be empty" in str(exc_info.value)
    # Should not call repository
    mock_repository.get_task_by_id.assert_not_called()


@pytest.mark.asyncio
async def test_create_task_success(task_service, mock_repository):
    """Test successful task creation."""
    # Setup mock
    expected_task = Task(
        id="created-id",
        title="Test Task",
        description="Test Description",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        due_date=None,
        completed_at=None,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    mock_repository.create_task.return_value = expected_task
    
    # Execute
    result = await task_service.create_task(
        title="Test Task",
        description="Test Description"
    )
    
    # Verify
    assert result == expected_task
    mock_repository.create_task.assert_called_once_with(
        title="Test Task",
        description="Test Description",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        due_date=None
    )


@pytest.mark.asyncio
async def test_create_task_empty_title(task_service, mock_repository):
    """Test create_task with empty title."""
    # Execute & Verify
    with pytest.raises(ValidationError) as exc_info:
        await task_service.create_task(title="")
    assert "Title cannot be empty" in str(exc_info.value)
    mock_repository.create_task.assert_not_called()


@pytest.mark.asyncio
async def test_create_task_defaults(task_service, mock_repository):
    """Test create_task applies defaults."""
    # Setup mock
    expected_task = Task(
        id="created-id",
        title="Test Task",
        description=None,
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        due_date=None,
        completed_at=None,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    mock_repository.create_task.return_value = expected_task
    
    # Execute
    result = await task_service.create_task(title="Test Task")
    
    # Verify defaults applied
    assert result == expected_task
    mock_repository.create_task.assert_called_once_with(
        title="Test Task",
        description=None,
        status=TaskStatus.PENDING,  # Default
        priority=TaskPriority.MEDIUM,  # Default
        due_date=None
    )


@pytest.mark.asyncio
async def test_update_task_success(task_service, mock_repository):
    """Test successful task update."""
    # Setup mock
    existing_task = Task(
        id="test-id",
        title="Original Title",
        description="Original Description",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        due_date=None,
        completed_at=None,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    updated_task = Task(
        id="test-id",
        title="Updated Title",
        description="Updated Description",
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.HIGH,
        due_date=None,
        completed_at=datetime.now(),
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    
    mock_repository.get_task_by_id.return_value = existing_task
    mock_repository.update_task.return_value = updated_task
    
    # Execute
    result = await task_service.update_task(
        task_id="test-id",
        title="Updated Title",
        description="Updated Description",
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.HIGH
    )
    
    # Verify
    assert result == updated_task
    mock_repository.get_task_by_id.assert_called_once_with("test-id")
    mock_repository.update_task.assert_called_once()
    # Check that completed_at was set due to status change
    call_args = mock_repository.update_task.call_args[1]
    assert call_args["completed_at"] is not None


@pytest.mark.asyncio
async def test_update_task_empty_id(task_service, mock_repository):
    """Test update_task with empty ID."""
    # Execute & Verify
    with pytest.raises(ValidationError) as exc_info:
        await task_service.update_task(task_id="")
    assert "Task ID cannot be empty" in str(exc_info.value)
    mock_repository.get_task_by_id.assert_not_called()
    mock_repository.update_task.assert_not_called()


@pytest.mark.asyncio
async def test_update_task_empty_title_validation(task_service, mock_repository):
    """Test update_task validates empty title."""
    # Setup mock
    existing_task = Task(
        id="test-id",
        title="Original Title",
        description=None,
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        due_date=None,
        completed_at=None,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    mock_repository.get_task_by_id.return_value = existing_task
    
    # Execute & Verify
    with pytest.raises(ValidationError) as exc_info:
        await task_service.update_task(task_id="test-id", title="")
    assert "Title cannot be empty" in str(exc_info.value)
    mock_repository.update_task.assert_not_called()


@pytest.mark.asyncio
async def test_update_task_no_changes(task_service, mock_repository):
    """Test update_task with no changes returns existing task without repository update."""
    # Setup mock
    existing_task = Task(
        id="test-id",
        title="Test Task",
        description=None,
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        due_date=None,
        completed_at=None,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    mock_repository.get_task_by_id.return_value = existing_task
    
    # Execute
    result = await task_service.update_task(task_id="test-id")
    
    # Verify
    assert result == existing_task
    mock_repository.get_task_by_id.assert_called_once_with("test-id")
    mock_repository.update_task.assert_not_called()


@pytest.mark.asyncio
async def test_complete_task_success(task_service, mock_repository):
    """Test successful task completion."""
    # Setup mock
    existing_task = Task(
        id="test-id",
        title="Test Task",
        description=None,
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        due_date=None,
        completed_at=None,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    completed_task = Task(
        id="test-id",
        title="Test Task",
        description=None,
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.MEDIUM,
        due_date=None,
        completed_at=datetime.now(),
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    
    mock_repository.get_task_by_id.return_value = existing_task
    mock_repository.complete_task.return_value = completed_task
    
    # Execute
    result = await task_service.complete_task("test-id")
    
    # Verify
    assert result == completed_task
    assert result.status == TaskStatus.COMPLETED
    assert result.completed_at is not None
    mock_repository.get_task_by_id.assert_called_once_with("test-id")
    mock_repository.complete_task.assert_called_once_with("test-id")


@pytest.mark.asyncio
async def test_complete_task_already_completed(task_service, mock_repository):
    """Test completing an already completed task (idempotent)."""
    # Setup mock
    already_completed_task = Task(
        id="test-id",
        title="Test Task",
        description=None,
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.MEDIUM,
        due_date=None,
        completed_at=datetime.now(),
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    
    mock_repository.get_task_by_id.return_value = already_completed_task
    
    # Execute
    result = await task_service.complete_task("test-id")
    
    # Verify - service returns early
    assert result == already_completed_task
    assert result.status == TaskStatus.COMPLETED
    mock_repository.get_task_by_id.assert_called_once_with("test-id")
    mock_repository.complete_task.assert_not_called()


@pytest.mark.asyncio
async def test_complete_task_empty_id(task_service, mock_repository):
    """Test complete_task with empty ID."""
    # Execute & Verify
    with pytest.raises(ValidationError) as exc_info:
        await task_service.complete_task("")
    assert "Task ID cannot be empty" in str(exc_info.value)
    mock_repository.get_task_by_id.assert_not_called()
    mock_repository.complete_task.assert_not_called()


@pytest.mark.asyncio
async def test_delete_task_success(task_service, mock_repository):
    """Test successful task deletion."""
    # Execute
    await task_service.delete_task("test-id")
    
    # Verify - service delegates directly to repository
    mock_repository.get_task_by_id.assert_not_called()
    mock_repository.delete_task.assert_called_once_with("test-id")


@pytest.mark.asyncio
async def test_delete_task_empty_id(task_service, mock_repository):
    """Test delete_task with empty ID."""
    # Execute & Verify
    with pytest.raises(ValidationError) as exc_info:
        await task_service.delete_task("")
    assert "Task ID cannot be empty" in str(exc_info.value)
    mock_repository.get_task_by_id.assert_not_called()
    mock_repository.delete_task.assert_not_called()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])