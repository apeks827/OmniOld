"""Integration tests for task management."""
import pytest
from datetime import datetime, timezone

from opti.db.connection import Database
from opti.domain.tasks import TaskService, TaskCreate, TaskUpdate, TaskStatus
from opti.shared.errors import NotFoundError, ValidationError


@pytest.mark.asyncio
async def test_create_task(test_db: Database, test_user: dict):
    """Test creating a task."""
    service = TaskService(test_db)
    
    task_data = TaskCreate(
        title="Test Task",
        description="Test description",
        priority=2,
        tags=["test", "important"]
    )
    
    task = await service.create_task(test_user["id"], task_data)
    
    assert task.id is not None
    assert task.user_id == test_user["id"]
    assert task.title == "Test Task"
    assert task.description == "Test description"
    assert task.status == TaskStatus.CAPTURED
    assert task.priority == 2
    assert task.tags == ["test", "important"]
    assert task.created_at is not None
    assert task.updated_at is not None


@pytest.mark.asyncio
async def test_get_task(test_db: Database, test_user: dict):
    """Test retrieving a task."""
    service = TaskService(test_db)
    
    # Create a task
    task_data = TaskCreate(title="Get Test Task")
    created_task = await service.create_task(test_user["id"], task_data)
    
    # Retrieve it
    retrieved_task = await service.get_task(created_task.id, test_user["id"])
    
    assert retrieved_task.id == created_task.id
    assert retrieved_task.title == "Get Test Task"


@pytest.mark.asyncio
async def test_get_nonexistent_task(test_db: Database, test_user: dict):
    """Test retrieving a nonexistent task."""
    service = TaskService(test_db)
    
    with pytest.raises(NotFoundError):
        await service.get_task("nonexistent-id", test_user["id"])


@pytest.mark.asyncio
async def test_list_tasks(test_db: Database, test_user: dict):
    """Test listing tasks."""
    service = TaskService(test_db)
    
    # Create multiple tasks
    for i in range(5):
        task_data = TaskCreate(title=f"Task {i}")
        await service.create_task(test_user["id"], task_data)
    
    # List all tasks
    tasks = await service.list_tasks(test_user["id"])
    
    assert len(tasks) == 5
    assert all(task.user_id == test_user["id"] for task in tasks)


@pytest.mark.asyncio
async def test_list_tasks_with_status_filter(test_db: Database, test_user: dict):
    """Test listing tasks with status filter."""
    service = TaskService(test_db)
    
    # Create tasks with different statuses
    task1_data = TaskCreate(title="Captured Task")
    task1 = await service.create_task(test_user["id"], task1_data)
    
    task2_data = TaskCreate(title="Planned Task")
    task2 = await service.create_task(test_user["id"], task2_data)
    await service.update_task(task2.id, test_user["id"], TaskUpdate(status=TaskStatus.PLANNED))
    
    # List only captured tasks
    captured_tasks = await service.list_tasks(test_user["id"], status=TaskStatus.CAPTURED)
    
    assert len(captured_tasks) == 1
    assert captured_tasks[0].status == TaskStatus.CAPTURED


@pytest.mark.asyncio
async def test_update_task(test_db: Database, test_user: dict):
    """Test updating a task."""
    service = TaskService(test_db)
    
    # Create a task
    task_data = TaskCreate(title="Original Title", priority=3)
    task = await service.create_task(test_user["id"], task_data)
    
    # Update it
    updates = TaskUpdate(
        title="Updated Title",
        priority=1,
        description="New description"
    )
    updated_task = await service.update_task(task.id, test_user["id"], updates)
    
    assert updated_task.title == "Updated Title"
    assert updated_task.priority == 1
    assert updated_task.description == "New description"
    assert updated_task.updated_at > task.updated_at


@pytest.mark.asyncio
async def test_update_task_status(test_db: Database, test_user: dict):
    """Test updating task status."""
    service = TaskService(test_db)
    
    # Create a task
    task_data = TaskCreate(title="Status Test")
    task = await service.create_task(test_user["id"], task_data)
    
    # Update status to planned
    updated = await service.update_task(
        task.id,
        test_user["id"],
        TaskUpdate(status=TaskStatus.PLANNED)
    )
    
    assert updated.status == TaskStatus.PLANNED


@pytest.mark.asyncio
async def test_invalid_status_transition(test_db: Database, test_user: dict):
    """Test invalid status transition."""
    service = TaskService(test_db)
    
    # Create a completed task
    task_data = TaskCreate(title="Completed Task")
    task = await service.create_task(test_user["id"], task_data)
    await service.complete_task(task.id, test_user["id"])
    
    # Try to transition to cancelled (not allowed from completed)
    with pytest.raises(ValidationError, match="Недопустимый переход статуса"):
        await service.update_task(
            task.id,
            test_user["id"],
            TaskUpdate(status=TaskStatus.CANCELLED)
        )


@pytest.mark.asyncio
async def test_delete_task(test_db: Database, test_user: dict):
    """Test deleting a task."""
    service = TaskService(test_db)
    
    # Create a task
    task_data = TaskCreate(title="To Delete")
    task = await service.create_task(test_user["id"], task_data)
    
    # Delete it
    await service.delete_task(task.id, test_user["id"])
    
    # Verify it's gone
    with pytest.raises(NotFoundError):
        await service.get_task(task.id, test_user["id"])


@pytest.mark.asyncio
async def test_complete_task(test_db: Database, test_user: dict):
    """Test completing a task."""
    service = TaskService(test_db)
    
    # Create a task
    task_data = TaskCreate(title="To Complete")
    task = await service.create_task(test_user["id"], task_data)
    
    # Complete it
    completed_task = await service.complete_task(task.id, test_user["id"])
    
    assert completed_task.status == TaskStatus.COMPLETED
    assert completed_task.completed_at is not None
    assert completed_task.completed_at <= datetime.now(timezone.utc)


@pytest.mark.asyncio
async def test_complete_already_completed_task(test_db: Database, test_user: dict):
    """Test completing an already completed task (idempotent)."""
    service = TaskService(test_db)
    
    # Create and complete a task
    task_data = TaskCreate(title="Already Completed")
    task = await service.create_task(test_user["id"], task_data)
    completed_task = await service.complete_task(task.id, test_user["id"])
    
    # Complete it again
    completed_again = await service.complete_task(task.id, test_user["id"])
    
    assert completed_again.status == TaskStatus.COMPLETED
    assert completed_again.completed_at == completed_task.completed_at


@pytest.mark.asyncio
async def test_complete_cancelled_task(test_db: Database, test_user: dict):
    """Test completing a cancelled task (should fail)."""
    service = TaskService(test_db)
    
    # Create and cancel a task
    task_data = TaskCreate(title="Cancelled Task")
    task = await service.create_task(test_user["id"], task_data)
    await service.update_task(
        task.id,
        test_user["id"],
        TaskUpdate(status=TaskStatus.CANCELLED)
    )
    
    # Try to complete it
    with pytest.raises(ValidationError, match="Нельзя завершить отменённую задачу"):
        await service.complete_task(task.id, test_user["id"])


@pytest.mark.asyncio
async def test_create_task_with_parent(test_db: Database, test_user: dict):
    """Test creating a task with a parent task."""
    service = TaskService(test_db)
    
    # Create parent task
    parent_data = TaskCreate(title="Parent Task")
    parent = await service.create_task(test_user["id"], parent_data)
    
    # Create child task
    child_data = TaskCreate(title="Child Task", parent_task_id=parent.id)
    child = await service.create_task(test_user["id"], child_data)
    
    assert child.parent_task_id == parent.id


@pytest.mark.asyncio
async def test_create_task_with_nonexistent_parent(test_db: Database, test_user: dict):
    """Test creating a task with nonexistent parent."""
    service = TaskService(test_db)
    
    child_data = TaskCreate(title="Orphan Task", parent_task_id="nonexistent-id")
    
    with pytest.raises(ValidationError, match="Родительская задача не найдена"):
        await service.create_task(test_user["id"], child_data)


@pytest.mark.asyncio
async def test_update_task_tags(test_db: Database, test_user: dict):
    """Test updating task tags."""
    service = TaskService(test_db)
    
    # Create task with tags
    task_data = TaskCreate(title="Tagged Task", tags=["initial"])
    task = await service.create_task(test_user["id"], task_data)
    
    # Update tags
    updated = await service.update_task(
        task.id,
        test_user["id"],
        TaskUpdate(tags=["updated", "new"])
    )
    
    assert updated.tags == ["updated", "new"]


@pytest.mark.asyncio
async def test_list_tasks_pagination(test_db: Database, test_user: dict):
    """Test task list pagination."""
    service = TaskService(test_db)
    
    # Create 10 tasks
    for i in range(10):
        task_data = TaskCreate(title=f"Task {i}")
        await service.create_task(test_user["id"], task_data)
    
    # Get first page
    page1 = await service.list_tasks(test_user["id"], limit=5, offset=0)
    assert len(page1) == 5
    
    # Get second page
    page2 = await service.list_tasks(test_user["id"], limit=5, offset=5)
    assert len(page2) == 5
    
    # Ensure no overlap
    page1_ids = {task.id for task in page1}
    page2_ids = {task.id for task in page2}
    assert page1_ids.isdisjoint(page2_ids)
