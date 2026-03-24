"""Unit tests for Tasks repository layer."""

import pytest
import aiosqlite
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.models import Task, TaskStatus, TaskPriority
from opti.core.errors import NotFoundError, DatabaseError


@pytest.fixture
def mock_cursor():
    """Create a mock database cursor."""
    cursor = AsyncMock(spec=aiosqlite.Cursor)
    return cursor


@pytest.fixture
def mock_connection(mock_cursor):
    """Create a mock database connection."""
    connection = AsyncMock(spec=aiosqlite.Connection)
    # Mock the execute method to return the cursor
    connection.execute = AsyncMock(return_value=mock_cursor)
    connection.commit = AsyncMock()
    return connection


@pytest.fixture
def task_repository(mock_connection):
    """Create a task repository with mock connection."""
    return TaskRepository(connection=mock_connection)


@pytest.mark.asyncio
async def test_list_tasks_success(task_repository, mock_connection, mock_cursor):
    """Test successful list_tasks call."""
    # Setup mock rows
    mock_rows = [
        {
            "id": "1",
            "title": "Task 1",
            "description": "Description 1",
            "status": "pending",
            "priority": "medium",
            "due_date": None,
            "completed_at": None,
            "created_at": "2024-01-01T10:00:00",
            "updated_at": "2024-01-01T10:00:00"
        },
        {
            "id": "2", 
            "title": "Task 2",
            "description": None,
            "status": "completed",
            "priority": "high",
            "due_date": "2024-12-31T23:59:59",
            "completed_at": "2024-01-02T12:00:00",
            "created_at": "2024-01-01T11:00:00",
            "updated_at": "2024-01-02T12:00:00"
        }
    ]
    mock_cursor.fetchall.return_value = mock_rows
    
    # Execute
    result = await task_repository.list_tasks()
    
    # Verify
    assert len(result) == 2
    assert isinstance(result[0], Task)
    assert result[0].id == "1"
    assert result[0].title == "Task 1"
    assert result[0].status == TaskStatus.PENDING
    assert result[1].id == "2"
    assert result[1].status == TaskStatus.COMPLETED
    assert result[1].priority == TaskPriority.HIGH
    assert result[1].due_date == datetime(2024, 12, 31, 23, 59, 59)
    
    # Verify query - note the space difference in ORDER BY clause
    call_args = mock_connection.execute.call_args
    query = call_args[0][0]
    params = call_args[0][1]
    
    assert "ORDER BY created_at DESC LIMIT ? OFFSET ?" in query
    assert params == [100, 0]


@pytest.mark.asyncio
async def test_list_tasks_with_filters(task_repository, mock_connection, mock_cursor):
    """Test list_tasks with status filter and pagination."""
    # Setup mock rows
    mock_cursor.fetchall.return_value = []
    
    # Execute
    result = await task_repository.list_tasks(
        status=TaskStatus.COMPLETED,
        limit=50,
        offset=10
    )
    
    # Verify
    assert result == []
    mock_connection.execute.assert_called_once_with(
        """
                SELECT id, title, description, status, priority, due_date, 
                       completed_at, created_at, updated_at
                FROM tasks
             WHERE status = ? ORDER BY created_at DESC LIMIT ? OFFSET ?""",
        ["completed", 50, 10]
    )


@pytest.mark.asyncio
async def test_list_tasks_database_error(task_repository, mock_connection, mock_cursor):
    """Test list_tasks handles database errors."""
    # Setup mock to raise exception
    mock_connection.execute.side_effect = Exception("Connection failed")
    
    # Execute & Verify
    with pytest.raises(DatabaseError) as exc_info:
        await task_repository.list_tasks()
    assert "Failed to list tasks" in str(exc_info.value)


@pytest.mark.asyncio
async def test_count_tasks_success(task_repository, mock_connection, mock_cursor):
    """Test successful count_tasks call."""
    # Setup mock result
    mock_cursor.fetchone.return_value = (42,)
    
    # Execute
    result = await task_repository.count_tasks()
    
    # Verify
    assert result == 42
    mock_connection.execute.assert_called_once_with(
        "SELECT COUNT(*) FROM tasks", []
    )


@pytest.mark.asyncio
async def test_count_tasks_with_filter(task_repository, mock_connection, mock_cursor):
    """Test count_tasks with status filter."""
    # Setup mock result
    mock_cursor.fetchone.return_value = (5,)
    
    # Execute
    result = await task_repository.count_tasks(status=TaskStatus.PENDING)
    
    # Verify
    assert result == 5
    mock_connection.execute.assert_called_once_with(
        "SELECT COUNT(*) FROM tasks WHERE status = ?", ["pending"]
    )


@pytest.mark.asyncio
async def test_count_tasks_database_error(task_repository, mock_connection, mock_cursor):
    """Test count_tasks handles database errors."""
    # Setup mock to raise exception
    mock_connection.execute.side_effect = Exception("Count failed")
    
    # Execute & Verify
    with pytest.raises(DatabaseError) as exc_info:
        await task_repository.count_tasks()
    assert "Failed to count tasks" in str(exc_info.value)


@pytest.mark.asyncio
async def test_get_task_by_id_success(task_repository, mock_connection, mock_cursor):
    """Test successful get_task_by_id call."""
    # Setup mock row
    mock_row = {
        "id": "test-id",
        "title": "Test Task",
        "description": "Test Description",
        "status": "pending",
        "priority": "medium",
        "due_date": "2024-12-31T23:59:59",
        "completed_at": None,
        "created_at": "2024-01-01T10:00:00",
        "updated_at": "2024-01-01T10:00:00"
    }
    mock_cursor.fetchone.return_value = mock_row
    
    # Execute
    result = await task_repository.get_task_by_id("test-id")
    
    # Verify
    assert isinstance(result, Task)
    assert result.id == "test-id"
    assert result.title == "Test Task"
    assert result.description == "Test Description"
    assert result.status == TaskStatus.PENDING
    assert result.priority == TaskPriority.MEDIUM
    assert result.due_date == datetime(2024, 12, 31, 23, 59, 59)
    assert result.completed_at is None
    assert result.created_at == datetime(2024, 1, 1, 10, 0, 0)
    
    # Verify query - note the trailing space difference
    call_args = mock_connection.execute.call_args
    query = call_args[0][0]
    params = call_args[0][1]
    
    assert "WHERE id = ?" in query
    assert params == ("test-id",)


@pytest.mark.asyncio
async def test_get_task_by_id_not_found(task_repository, mock_connection, mock_cursor):
    """Test get_task_by_id with non-existent ID."""
    # Setup mock to return None
    mock_cursor.fetchone.return_value = None
    
    # Execute & Verify
    with pytest.raises(NotFoundError) as exc_info:
        await task_repository.get_task_by_id("nonexistent-id")
    assert "Task not found" in str(exc_info.value)
    assert exc_info.value.details == {"task_id": "nonexistent-id"}


@pytest.mark.asyncio
async def test_get_task_by_id_database_error(task_repository, mock_connection, mock_cursor):
    """Test get_task_by_id handles database errors."""
    # Setup mock to raise exception
    mock_connection.execute.side_effect = Exception("Query failed")
    
    # Execute & Verify
    with pytest.raises(DatabaseError) as exc_info:
        await task_repository.get_task_by_id("test-id")
    assert "Failed to get task" in str(exc_info.value)
    assert exc_info.value.details == {"task_id": "test-id"}


@pytest.mark.asyncio
async def test_create_task_success(task_repository, mock_connection, mock_cursor):
    """Test successful create_task call."""
    # Setup mock for the subsequent get_task_by_id call
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = {
        "id": "new-id",
        "title": "New Task",
        "description": "New Description",
        "status": "pending",
        "priority": "medium",
        "due_date": None,
        "completed_at": None,
        "created_at": "2024-01-01T10:00:00",
        "updated_at": "2024-01-01T10:00:00"
    }
    mock_connection.execute = AsyncMock(side_effect=[
        mock_cursor,  # For INSERT
        get_task_mock_cursor  # For subsequent SELECT
    ])
    
    # Mock datetime for consistent testing
    with patch('opti.domains.tasks.repository.datetime') as mock_datetime:
        mock_datetime.now.return_value.isoformat.return_value = "2024-01-01T10:00:00"
        
        # Execute
        result = await task_repository.create_task(
            title="New Task",
            description="New Description"
        )
    
    # Verify
    assert isinstance(result, Task)
    assert result.id == "new-id"
    assert result.title == "New Task"
    
    # Verify insert query was called
    assert mock_connection.execute.call_count == 2  # INSERT and SELECT
    insert_call = mock_connection.execute.call_args_list[0]
    assert "INSERT INTO tasks" in insert_call[0][0]
    
    mock_connection.commit.assert_called_once()


@pytest.mark.asyncio
async def test_create_task_with_due_date(task_repository, mock_connection, mock_cursor):
    """Test create_task with due_date."""
    # Setup mock for the subsequent get_task_by_id call
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = {
        "id": "new-id",
        "title": "Task with Due Date",
        "description": None,
        "status": "pending",
        "priority": "medium",
        "due_date": "2024-12-31T23:59:59",
        "completed_at": None,
        "created_at": "2024-01-01T10:00:00",
        "updated_at": "2024-01-01T10:00:00"
    }
    mock_connection.execute = AsyncMock(side_effect=[
        mock_cursor,  # For INSERT
        get_task_mock_cursor  # For subsequent SELECT
    ])
    
    due_date = datetime(2024, 12, 31, 23, 59, 59)
    
    # Don't patch datetime - just verify the behavior
    result = await task_repository.create_task(
        title="Task with Due Date",
        due_date=due_date
    )
    
    # Verify
    assert result.due_date == due_date
    
    # Verify due_date was converted to ISO format in the insert
    insert_call = mock_connection.execute.call_args_list[0]
    params = insert_call[0][1]
    # The due_date parameter should be in the correct position
    assert params[5] == "2024-12-31T23:59:59"  # ISO format


@pytest.mark.asyncio
async def test_create_task_database_error(task_repository, mock_connection, mock_cursor):
    """Test create_task handles database errors."""
    # Setup mock to raise exception on INSERT
    mock_connection.execute.side_effect = Exception("Insert failed")
    
    # Execute & Verify
    with pytest.raises(DatabaseError) as exc_info:
        await task_repository.create_task(title="Test Task")
    assert "Failed to create task" in str(exc_info.value)


@pytest.mark.asyncio
async def test_update_task_success(task_repository, mock_connection, mock_cursor):
    """Test successful update_task call."""
    # Setup mocks for the sequence of calls: get_task_by_id -> update -> get_task_by_id again
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = {
        "id": "test-id",
        "title": "Updated Task",
        "description": "Updated Description",
        "status": "completed",
        "priority": "high",
        "due_date": None,
        "completed_at": "2024-01-02T12:00:00",
        "created_at": "2024-01-01T10:00:00",
        "updated_at": "2024-01-02T12:00:00"
    }
    
    # Return the get_task_mock_cursor for both get_task_by_id calls, and regular cursor for UPDATE
    mock_connection.execute = AsyncMock(side_effect=[
        get_task_mock_cursor,  # First get_task_by_id (exists check)
        mock_cursor,           # UPDATE statement
        get_task_mock_cursor   # Second get_task_by_id (return updated)
    ])
    
    # Mock datetime for consistent testing
    with patch('opti.domains.tasks.repository.datetime') as mock_datetime:
        mock_datetime.now.return_value.isoformat.return_value = "2024-01-02T12:00:00"
        
        # Execute
        result = await task_repository.update_task(
            task_id="test-id",
            title="Updated Task",
            description="Updated Description",
            status=TaskStatus.COMPLETED,
            priority=TaskPriority.HIGH
        )
    
    # Verify
    assert isinstance(result, Task)
    assert result.title == "Updated Task"
    assert result.status == TaskStatus.COMPLETED
    assert result.priority == TaskPriority.HIGH
    
    # Should have 3 calls: check exists, update, return updated
    assert mock_connection.execute.call_count == 3
    update_call = mock_connection.execute.call_args_list[1]  # Second call (after check)
    query = update_call[0][0]
    params = update_call[0][1]
    
    assert "UPDATE tasks SET" in query
    assert "title = ?" in query
    assert "description = ?" in query
    assert "status = ?" in query
    assert "priority = ?" in query
    assert "updated_at = ?" in query
    assert "WHERE id = ?" in query
    
    assert params[-1] == "test-id"  # task_id at the end
    assert params[-2] == "2024-01-02T12:00:00"  # updated_at
    
    mock_connection.commit.assert_called_once()


@pytest.mark.asyncio
async def test_update_task_not_found(task_repository, mock_connection, mock_cursor):
    """Test update_task with non-existent ID."""
    # Setup mock for get_task_by_id to return None (not found)
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = None
    mock_connection.execute = AsyncMock(return_value=get_task_mock_cursor)
    
    # Execute & Verify
    with pytest.raises(NotFoundError) as exc_info:
        await task_repository.update_task(task_id="nonexistent", title="New Title")
    assert "Task not found" in str(exc_info.value)


@pytest.mark.asyncio
async def test_update_task_no_changes(task_repository, mock_connection, mock_cursor):
    """Test update_task with no changes."""
    # Setup mocks for get_task_by_id call (both initial and final)
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = {
        "id": "test-id",
        "title": "Test Task",
        "description": None,
        "status": "pending",
        "priority": "medium",
        "due_date": None,
        "completed_at": None,
        "created_at": "2024-01-01T10:00:00",
        "updated_at": "2024-01-01T10:00:00"
    }
    
    mock_connection.execute = AsyncMock(return_value=get_task_mock_cursor)
    
    # Execute with no updates
    result = await task_repository.update_task(task_id="test-id")
    
    # Verify
    assert isinstance(result, Task)
    assert result.title == "Test Task"
    
    # Should call get_task_by_id twice: once to check existence, once to return the same task
    assert mock_connection.execute.call_count == 2
    mock_connection.commit.assert_not_called()


@pytest.mark.asyncio
async def test_update_task_database_error(task_repository, mock_connection, mock_cursor):
    """Test update_task handles database errors."""
    # Setup mock for get_task_by_id to succeed
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = {
        "id": "test-id",
        "title": "Test Task",
        "description": None,
        "status": "pending",
        "priority": "medium",
        "due_date": None,
        "completed_at": None,
        "created_at": "2024-01-01T10:00:00",
        "updated_at": "2024-01-01T10:00:00"
    }
    
    # Setup mock to raise exception on UPDATE
    mock_connection.execute = AsyncMock(side_effect=[
        get_task_mock_cursor,  # First call (get_task_by_id)
        Exception("Update failed")  # Second call (UPDATE)
    ])
    
    # Execute & Verify
    with pytest.raises(DatabaseError) as exc_info:
        await task_repository.update_task(task_id="test-id", title="New Title")
    assert "Failed to update task" in str(exc_info.value)
    assert exc_info.value.details == {"task_id": "test-id"}


@pytest.mark.asyncio
async def test_complete_task_success(task_repository, mock_connection, mock_cursor):
    """Test successful complete_task call."""
    # Setup mock cursors for the two execute calls: UPDATE and then get_task_by_id
    update_cursor = AsyncMock(spec=aiosqlite.Cursor)
    update_cursor.fetchone.return_value = None
    
    get_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_cursor.fetchone.return_value = {
        "id": "test-id",
        "title": "Completed Task",
        "description": None,
        "status": "completed",
        "priority": "medium",
        "due_date": None,
        "completed_at": "2024-01-02T12:00:00",
        "created_at": "2024-01-01T10:00:00",
        "updated_at": "2024-01-02T12:00:00"
    }
    
    mock_connection.execute = AsyncMock(side_effect=[update_cursor, get_cursor])
    
    # Execute
    result = await task_repository.complete_task("test-id")
    
    # Verify
    assert isinstance(result, Task)
    assert result.status == TaskStatus.COMPLETED
    assert result.completed_at == datetime(2024, 1, 2, 12, 0, 0)
    
    # Verify the UPDATE was called with the correct parameters
    assert mock_connection.execute.call_count == 2
    update_call = mock_connection.execute.call_args_list[0]
    query = update_call[0][0]
    params = update_call[0][1]
    
    assert "UPDATE tasks" in query
    assert "SET status = ?, completed_at = ?, updated_at = ?" in query
    assert "WHERE id = ?" in query
    assert params[0] == "completed"
    assert params[3] == "test-id"
    
    # Verify commit was called
    mock_connection.commit.assert_called_once()


@pytest.mark.asyncio
async def test_complete_task_not_found(task_repository, mock_connection, mock_cursor):
    """Test complete_task with non-existent ID."""
    # Setup mock to return None for get_task_by_id
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = None
    mock_connection.execute = AsyncMock(return_value=get_task_mock_cursor)
    
    # Execute & Verify
    with pytest.raises(NotFoundError) as exc_info:
        await task_repository.complete_task("nonexistent")
    assert "Task not found" in str(exc_info.value)


@pytest.mark.asyncio
async def test_complete_task_database_error(task_repository, mock_connection, mock_cursor):
    """Test complete_task handles database errors."""
    # Setup mock for get_task_by_id to succeed
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = {
        "id": "test-id",
        "title": "Test Task",
        "description": None,
        "status": "pending",
        "priority": "medium",
        "due_date": None,
        "completed_at": None,
        "created_at": "2024-01-01T10:00:00",
        "updated_at": "2024-01-01T10:00:00"
    }
    
    # Setup mock to raise exception on UPDATE
    mock_connection.execute = AsyncMock(side_effect=[
        get_task_mock_cursor,  # First call (get_task_by_id)
        Exception("Complete failed")  # Second call (UPDATE)
    ])
    
    # Execute & Verify
    with pytest.raises(DatabaseError) as exc_info:
        await task_repository.complete_task("test-id")
    assert "Failed to complete task" in str(exc_info.value)
    assert exc_info.value.details == {"task_id": "test-id"}


@pytest.mark.asyncio
async def test_delete_task_success(task_repository, mock_connection, mock_cursor):
    """Test successful delete_task call."""
    # Setup mock for get_task_by_id
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = {
        "id": "test-id",
        "title": "Task to Delete",
        "description": None,
        "status": "pending",
        "priority": "medium",
        "due_date": None,
        "completed_at": None,
        "created_at": "2024-01-01T10:00:00",
        "updated_at": "2024-01-01T10:00:00"
    }
    
    mock_connection.execute = AsyncMock(side_effect=[
        get_task_mock_cursor,  # First call (get_task_by_id)
        mock_cursor            # Second call (DELETE)
    ])
    
    # Execute
    await task_repository.delete_task("test-id")
    
    # Verify
    # Should have 2 calls: get_task_by_id and DELETE
    assert mock_connection.execute.call_count == 2
    
    delete_call = mock_connection.execute.call_args_list[1]  # Second call
    assert delete_call[0][0] == "DELETE FROM tasks WHERE id = ?"
    assert delete_call[0][1] == ("test-id",)  # Tuple, not list
    
    mock_connection.commit.assert_called_once()


@pytest.mark.asyncio
async def test_delete_task_not_found(task_repository, mock_connection, mock_cursor):
    """Test delete_task with non-existent ID."""
    # Setup mock to return None for get_task_by_id
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = None
    mock_connection.execute = AsyncMock(return_value=get_task_mock_cursor)
    
    # Execute & Verify
    with pytest.raises(NotFoundError) as exc_info:
        await task_repository.delete_task("nonexistent")
    assert "Task not found" in str(exc_info.value)


@pytest.mark.asyncio
async def test_delete_task_database_error(task_repository, mock_connection, mock_cursor):
    """Test delete_task handles database errors."""
    # Setup mock for get_task_by_id to succeed
    get_task_mock_cursor = AsyncMock(spec=aiosqlite.Cursor)
    get_task_mock_cursor.fetchone.return_value = {
        "id": "test-id",
        "title": "Test Task",
        "description": None,
        "status": "pending",
        "priority": "medium",
        "due_date": None,
        "completed_at": None,
        "created_at": "2024-01-01T10:00:00",
        "updated_at": "2024-01-01T10:00:00"
    }
    
    # Setup mock to raise exception on DELETE
    mock_connection.execute = AsyncMock(side_effect=[
        get_task_mock_cursor,  # First call (get_task_by_id)
        Exception("Delete failed")  # Second call (DELETE)
    ])
    
    # Execute & Verify
    with pytest.raises(DatabaseError) as exc_info:
        await task_repository.delete_task("test-id")
    assert "Failed to delete task" in str(exc_info.value)
    assert exc_info.value.details == {"task_id": "test-id"}


if __name__ == "__main__":
    pytest.main([__file__, "-v"])