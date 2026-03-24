"""Integration tests for calendar management."""
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError as PydanticValidationError

from opti.db.connection import Database
from opti.domain.calendar import CalendarSlotCreate, CalendarSlotService, CalendarSlotUpdate
from opti.domain.calendar.models import SlotStatus, SlotType
from opti.shared.errors import ConflictError, NotFoundError, ValidationError


@pytest.mark.asyncio
async def test_create_calendar_slot(test_db: Database, test_user: dict):
    """Test creating a calendar slot."""
    service = CalendarSlotService(test_db)
    
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    end_time = datetime.now(timezone.utc) + timedelta(hours=2)
    
    slot_data = CalendarSlotCreate(
        title="Test Meeting",
        description="A test meeting",
        start_time=start_time,
        end_time=end_time,
        slot_type=SlotType.MEETING,
        priority=2
    )
    
    slot = await service.create_slot(test_user["id"], slot_data)
    
    assert slot.id is not None
    assert slot.user_id == test_user["id"]
    assert slot.title == "Test Meeting"
    assert slot.description == "A test meeting"
    assert slot.start_time == start_time
    assert slot.end_time == end_time
    assert slot.slot_type == SlotType.MEETING
    assert slot.priority == 2
    assert slot.status == SlotStatus.SCHEDULED
    assert slot.created_at is not None
    assert slot.updated_at is not None


@pytest.mark.asyncio
async def test_get_calendar_slot(test_db: Database, test_user: dict):
    """Test retrieving a calendar slot."""
    service = CalendarSlotService(test_db)
    
    # Create a slot
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    end_time = datetime.now(timezone.utc) + timedelta(hours=2)
    
    slot_data = CalendarSlotCreate(
        title="Get Test Slot",
        start_time=start_time,
        end_time=end_time,
        slot_type=SlotType.EVENT
    )
    created_slot = await service.create_slot(test_user["id"], slot_data)
    
    # Retrieve it
    retrieved_slot = await service.get_slot(created_slot.id, test_user["id"])
    
    assert retrieved_slot.id == created_slot.id
    assert retrieved_slot.title == "Get Test Slot"


@pytest.mark.asyncio
async def test_get_nonexistent_calendar_slot(test_db: Database, test_user: dict):
    """Test retrieving a nonexistent calendar slot."""
    service = CalendarSlotService(test_db)
    
    with pytest.raises(NotFoundError):
        await service.get_slot("nonexistent-id", test_user["id"])


@pytest.mark.asyncio
async def test_list_calendar_slots(test_db: Database, test_user: dict):
    """Test listing calendar slots."""
    service = CalendarSlotService(test_db)
    
    # Create multiple slots
    for i in range(3):
        start_time = datetime.now(timezone.utc) + timedelta(hours=i+1)
        end_time = datetime.now(timezone.utc) + timedelta(hours=i+2)
        
        slot_data = CalendarSlotCreate(
            title=f"Slot {i}",
            start_time=start_time,
            end_time=end_time,
            slot_type=SlotType.EVENT
        )
        await service.create_slot(test_user["id"], slot_data)
    
    # List all slots
    slots = await service.list_slots(test_user["id"])
    
    assert len(slots) == 3
    assert all(slot.user_id == test_user["id"] for slot in slots)


@pytest.mark.asyncio
async def test_list_calendar_slots_with_filters(test_db: Database, test_user: dict):
    """Test listing calendar slots with filters."""
    service = CalendarSlotService(test_db)
    
    # Create slots with different types
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    end_time = datetime.now(timezone.utc) + timedelta(hours=2)
    
    meeting_data = CalendarSlotCreate(
        title="Meeting",
        start_time=start_time,
        end_time=end_time,
        slot_type=SlotType.MEETING
    )
    meeting = await service.create_slot(test_user["id"], meeting_data)
    
    task_data = CalendarSlotCreate(
        title="Task Execution",
        start_time=start_time + timedelta(hours=2),
        end_time=end_time + timedelta(hours=2),
        slot_type=SlotType.TASK_EXECUTION
    )
    task = await service.create_slot(test_user["id"], task_data)
    
    # List only meetings
    meetings = await service.list_slots(test_user["id"], slot_type=SlotType.MEETING)
    
    assert len(meetings) == 1
    assert meetings[0].slot_type == SlotType.MEETING


@pytest.mark.asyncio
async def test_update_calendar_slot(test_db: Database, test_user: dict):
    """Test updating a calendar slot."""
    service = CalendarSlotService(test_db)
    
    # Create a slot
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    end_time = datetime.now(timezone.utc) + timedelta(hours=2)
    
    slot_data = CalendarSlotCreate(
        title="Original Title",
        start_time=start_time,
        end_time=end_time,
        slot_type=SlotType.EVENT,
        priority=3
    )
    slot = await service.create_slot(test_user["id"], slot_data)
    
    # Update it
    updates = CalendarSlotUpdate(
        title="Updated Title",
        priority=1,
        description="New description"
    )
    updated_slot = await service.update_slot(slot.id, test_user["id"], updates)
    
    assert updated_slot.title == "Updated Title"
    assert updated_slot.priority == 1
    assert updated_slot.description == "New description"
    assert updated_slot.updated_at > slot.updated_at


@pytest.mark.asyncio
async def test_update_calendar_slot_with_time_change(test_db: Database, test_user: dict):
    """Test updating a calendar slot with time changes."""
    service = CalendarSlotService(test_db)
    
    # Create a slot
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    end_time = datetime.now(timezone.utc) + timedelta(hours=2)
    
    slot_data = CalendarSlotCreate(
        title="Time Change Test",
        start_time=start_time,
        end_time=end_time,
        slot_type=SlotType.EVENT
    )
    slot = await service.create_slot(test_user["id"], slot_data)
    
    # Update times
    new_start = start_time + timedelta(hours=2)
    new_end = end_time + timedelta(hours=2)
    
    updates = CalendarSlotUpdate(
        start_time=new_start,
        end_time=new_end
    )
    updated_slot = await service.update_slot(slot.id, test_user["id"], updates)
    
    assert updated_slot.start_time == new_start
    assert updated_slot.end_time == new_end


@pytest.mark.asyncio
async def test_delete_calendar_slot(test_db: Database, test_user: dict):
    """Test deleting a calendar slot."""
    service = CalendarSlotService(test_db)
    
    # Create a slot
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    end_time = datetime.now(timezone.utc) + timedelta(hours=2)
    
    slot_data = CalendarSlotCreate(
        title="To Delete",
        start_time=start_time,
        end_time=end_time,
        slot_type=SlotType.EVENT
    )
    slot = await service.create_slot(test_user["id"], slot_data)
    
    # Delete it
    await service.delete_slot(slot.id, test_user["id"])
    
    # Verify it's gone
    with pytest.raises(NotFoundError):
        await service.get_slot(slot.id, test_user["id"])


@pytest.mark.asyncio
async def test_create_calendar_slot_with_conflict(test_db: Database, test_user: dict):
    """Test creating a calendar slot that conflicts with an existing one."""
    service = CalendarSlotService(test_db)
    
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    end_time = datetime.now(timezone.utc) + timedelta(hours=2)
    
    # Create first slot
    slot1_data = CalendarSlotCreate(
        title="First Slot",
        start_time=start_time,
        end_time=end_time,
        slot_type=SlotType.EVENT
    )
    await service.create_slot(test_user["id"], slot1_data)
    
    # Try to create overlapping slot
    slot2_data = CalendarSlotCreate(
        title="Overlapping Slot",
        start_time=start_time + timedelta(minutes=30),  # Overlaps with first
        end_time=end_time + timedelta(minutes=30),
        slot_type=SlotType.EVENT
    )
    
    with pytest.raises(ConflictError):
        await service.create_slot(test_user["id"], slot2_data)


@pytest.mark.asyncio
async def test_update_calendar_slot_with_conflict(test_db: Database, test_user: dict):
    """Test updating a calendar slot to create a conflict."""
    service = CalendarSlotService(test_db)
    
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    end_time = datetime.now(timezone.utc) + timedelta(hours=2)
    
    # Create two slots
    slot1_data = CalendarSlotCreate(
        title="First Slot",
        start_time=start_time,
        end_time=end_time,
        slot_type=SlotType.EVENT
    )
    slot1 = await service.create_slot(test_user["id"], slot1_data)
    
    slot2_data = CalendarSlotCreate(
        title="Second Slot",
        start_time=end_time + timedelta(minutes=30),  # No overlap initially
        end_time=end_time + timedelta(hours=1),
        slot_type=SlotType.EVENT
    )
    slot2 = await service.create_slot(test_user["id"], slot2_data)
    
    # Try to update second slot to overlap with first
    updates = CalendarSlotUpdate(
        start_time=start_time + timedelta(minutes=15)  # Now overlaps with first
    )
    
    with pytest.raises(ConflictError):
        await service.update_slot(slot2.id, test_user["id"], updates)


@pytest.mark.asyncio
async def test_get_slots_by_time_range(test_db: Database, test_user: dict):
    """Test getting calendar slots by time range."""
    service = CalendarSlotService(test_db)
    
    # Create slots in different time ranges
    base_time = datetime.now(timezone.utc)
    
    # Slot 1: 1-2 PM
    slot1_data = CalendarSlotCreate(
        title="Morning Slot",
        start_time=base_time.replace(hour=13, minute=0, second=0, microsecond=0),
        end_time=base_time.replace(hour=14, minute=0, second=0, microsecond=0),
        slot_type=SlotType.EVENT
    )
    slot1 = await service.create_slot(test_user["id"], slot1_data)
    
    # Slot 2: 3-4 PM
    slot2_data = CalendarSlotCreate(
        title="Afternoon Slot",
        start_time=base_time.replace(hour=15, minute=0, second=0, microsecond=0),
        end_time=base_time.replace(hour=16, minute=0, second=0, microsecond=0),
        slot_type=SlotType.EVENT
    )
    slot2 = await service.create_slot(test_user["id"], slot2_data)
    
    # Get slots in afternoon range (2-5 PM)
    afternoon_start = base_time.replace(hour=14, minute=0, second=0, microsecond=0)
    afternoon_end = base_time.replace(hour=17, minute=0, second=0, microsecond=0)
    
    afternoon_slots = await service.get_slots_by_time_range(
        test_user["id"], afternoon_start, afternoon_end
    )
    
    assert len(afternoon_slots) == 1
    assert afternoon_slots[0].id == slot2.id


@pytest.mark.asyncio
async def test_create_recurring_slots(test_db: Database, test_user: dict):
    """Test creating recurring calendar slots."""
    service = CalendarSlotService(test_db)
    
    start_time = datetime.now(timezone.utc).replace(hour=10, minute=0, second=0, microsecond=0)
    end_time = start_time.replace(hour=11, minute=0)
    
    slot_data = CalendarSlotCreate(
        title="Daily Meeting",
        start_time=start_time,
        end_time=end_time,
        slot_type=SlotType.MEETING,
        priority=2
    )
    
    recurring_slots = await service.create_recurring_slots(
        test_user["id"], slot_data, "daily", 3
    )
    
    assert len(recurring_slots) == 3
    
    # Check that they're spaced a day apart
    for i, slot in enumerate(recurring_slots):
        expected_start = start_time + timedelta(days=i)
        expected_end = end_time + timedelta(days=i)
        assert slot.start_time.date() == expected_start.date()
        assert slot.end_time.date() == expected_end.date()


@pytest.mark.asyncio
async def test_create_recurring_slots_weekly(test_db: Database, test_user: dict):
    """Test creating weekly recurring calendar slots."""
    service = CalendarSlotService(test_db)
    
    start_time = datetime.now(timezone.utc).replace(hour=10, minute=0, second=0, microsecond=0)
    end_time = start_time.replace(hour=11, minute=0)
    
    slot_data = CalendarSlotCreate(
        title="Weekly Meeting",
        start_time=start_time,
        end_time=end_time,
        slot_type=SlotType.MEETING
    )
    
    recurring_slots = await service.create_recurring_slots(
        test_user["id"], slot_data, "weekly", 2
    )
    
    assert len(recurring_slots) == 2
    
    # Check that they're spaced a week apart
    if len(recurring_slots) >= 2:
        time_diff = recurring_slots[1].start_time - recurring_slots[0].start_time
        assert time_diff.days == 7  # Exactly one week apart


@pytest.mark.asyncio
async def test_invalid_time_range_validation(test_db: Database, test_user: dict):
    """Test validation for invalid time ranges."""
    _ = CalendarSlotService(test_db)

    # End time before start time
    start_time = datetime.now(timezone.utc) + timedelta(hours=2)
    end_time = datetime.now(timezone.utc) + timedelta(hours=1)

    with pytest.raises(PydanticValidationError):
        CalendarSlotCreate(
            title="Invalid Time Range",
            start_time=start_time,
            end_time=end_time,
            slot_type=SlotType.EVENT,
        )


@pytest.mark.asyncio
async def test_priority_bounds_validation(test_db: Database, test_user: dict):
    """Test validation for priority bounds."""
    # Test priority too low - should fail at Pydantic validation level
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    end_time = datetime.now(timezone.utc) + timedelta(hours=2)
    
    with pytest.raises(PydanticValidationError):
        CalendarSlotCreate(
            title="Low Priority",
            start_time=start_time,
            end_time=end_time,
            slot_type=SlotType.EVENT,
            priority=0  # Below minimum
        )
    
    # Test priority too high - should fail at Pydantic validation level
    with pytest.raises(PydanticValidationError):
        CalendarSlotCreate(
            title="High Priority",
            start_time=start_time,
            end_time=end_time,
            slot_type=SlotType.EVENT,
            priority=6  # Above maximum
        )