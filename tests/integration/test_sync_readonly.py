"""Tests for read-only enforcement of imported Apple Calendar slots."""

import pytest
import pytest_asyncio
from datetime import datetime, timedelta

from opti.domains.calendar.repository import CalendarRepository
from opti.domains.calendar.service import CalendarService
from opti.core.errors import ConflictError


@pytest_asyncio.fixture
async def calendar_service(test_db):
    """Create calendar service for tests."""
    calendar_repo = CalendarRepository(test_db)
    return CalendarService(calendar_repo)


@pytest.mark.asyncio
async def test_imported_slot_is_read_only(calendar_service):
    """Test that imported Apple Calendar slots are marked read-only."""
    # Create a slot imported from Apple
    slot = await calendar_service.create_slot(
        title="Imported Event",
        start_time=datetime.now() + timedelta(hours=1),
        end_time=datetime.now() + timedelta(hours=2),
    )
    
    # Mark it as imported
    await calendar_service.repository.update_slot(
        slot.id,
        external_id="apple-evt-123",
        sync_direction='from_external',
    )
    
    # Reload to get updated state
    imported_slot = await calendar_service.get_slot(slot.id)
    
    assert imported_slot.sync_direction == 'from_external'
    assert imported_slot.is_imported_from_apple is True
    assert imported_slot.read_only is True


@pytest.mark.asyncio
async def test_cannot_update_imported_slot(calendar_service):
    """Test that imported slots cannot be updated."""
    # Create and mark as imported
    slot = await calendar_service.create_slot(
        title="Imported Event",
        start_time=datetime.now() + timedelta(hours=1),
        end_time=datetime.now() + timedelta(hours=2),
    )
    
    await calendar_service.repository.update_slot(
        slot.id,
        external_id="apple-evt-123",
        sync_direction='from_external',
    )
    
    # Try to update - should raise ConflictError
    with pytest.raises(ConflictError) as exc_info:
        await calendar_service.update_slot(
            slot.id,
            title="Modified Title",
        )
    
    assert "read-only" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_cannot_delete_imported_slot(calendar_service):
    """Test that imported slots cannot be deleted."""
    # Create and mark as imported
    slot = await calendar_service.create_slot(
        title="Imported Event",
        start_time=datetime.now() + timedelta(hours=1),
        end_time=datetime.now() + timedelta(hours=2),
    )
    
    await calendar_service.repository.update_slot(
        slot.id,
        external_id="apple-evt-123",
        sync_direction='from_external',
    )
    
    # Try to delete - should raise ConflictError
    with pytest.raises(ConflictError) as exc_info:
        await calendar_service.delete_slot(slot.id)
    
    assert "read-only" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_can_update_local_projection_slot(calendar_service):
    """Test that local Opti-owned projection slots can be updated."""
    # Create a normal local projection slot
    slot = await calendar_service.create_slot(
        title="My Event",
        start_time=datetime.now() + timedelta(hours=1),
        end_time=datetime.now() + timedelta(hours=2),
    )
    
    assert slot.sync_direction == 'to_external'
    assert slot.is_imported_from_apple is False
    assert slot.read_only is False
    
    # Should be able to update
    updated = await calendar_service.update_slot(
        slot.id,
        title="Modified Title",
    )
    
    assert updated.title == "Modified Title"


@pytest.mark.asyncio
async def test_can_delete_local_projection_slot(calendar_service):
    """Test that local Opti-owned projection slots can be deleted."""
    # Create a normal local projection slot
    slot = await calendar_service.create_slot(
        title="My Event",
        start_time=datetime.now() + timedelta(hours=1),
        end_time=datetime.now() + timedelta(hours=2),
    )
    
    # Should be able to delete
    await calendar_service.delete_slot(slot.id)
    
    # Verify it's gone
    with pytest.raises(Exception):  # NotFoundError
        await calendar_service.get_slot(slot.id)
