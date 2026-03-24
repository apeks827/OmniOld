"""Unit tests for CalDAV client."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch, MagicMock

from opti.integrations.apple_calendar.client import (
    CalDAVClient,
    CalDAVError,
    CalDAVAuthError,
    CalDAVNetworkError,
    CalDAVConflictError,
)


@pytest.fixture
def caldav_client():
    """Create CalDAV client instance."""
    return CalDAVClient(
        server_url="https://caldav.icloud.com",
        username="test@icloud.com",
        password="test-app-password"
    )


@pytest.fixture
def sample_event_data():
    """Sample event data for testing."""
    return {
        'title': 'Test Event',
        'start_time': datetime(2026, 3, 25, 10, 0),
        'end_time': datetime(2026, 3, 25, 11, 0),
        'description': 'Test description',
        'location': 'Test location',
        'uid': 'test-uid-123'
    }


class TestCalDAVClientConnection:
    """Test CalDAV client connection and authentication."""

    @pytest.mark.asyncio
    async def test_connect_success(self, caldav_client):
        """Test successful connection."""
        with patch('caldav.DAVClient') as mock_dav_client:
            mock_client_instance = Mock()
            mock_principal = Mock()
            mock_client_instance.principal.return_value = mock_principal
            mock_dav_client.return_value = mock_client_instance
            
            result = await caldav_client.connect()
            
            assert result is True
            assert caldav_client._client is not None
            assert caldav_client._principal is not None
            mock_dav_client.assert_called_once_with(
                url="https://caldav.icloud.com",
                username="test@icloud.com",
                password="test-app-password"
            )

    @pytest.mark.asyncio
    async def test_connect_auth_failure(self, caldav_client):
        """Test connection with authentication failure."""
        with patch('caldav.DAVClient') as mock_dav_client:
            mock_client_instance = Mock()
            
            # Mock caldav.lib.error.AuthorizationError
            from caldav.lib import error as caldav_error
            mock_client_instance.principal.side_effect = caldav_error.AuthorizationError("401 Unauthorized")
            mock_dav_client.return_value = mock_client_instance
            
            with pytest.raises(CalDAVAuthError):
                await caldav_client.connect()

    @pytest.mark.asyncio
    async def test_disconnect(self, caldav_client):
        """Test disconnect cleanup."""
        caldav_client._client = Mock()
        caldav_client._principal = Mock()
        caldav_client._calendar = Mock()
        
        await caldav_client.disconnect()
        
        assert caldav_client._client is None
        assert caldav_client._principal is None
        assert caldav_client._calendar is None


class TestCalDAVClientEventParsing:
    """Test VEVENT parsing and building."""

    def test_build_vevent(self, caldav_client, sample_event_data):
        """Test building iCalendar VEVENT from event data."""
        ical_data = caldav_client._build_vevent(sample_event_data)
        
        assert 'BEGIN:VCALENDAR' in ical_data
        assert 'BEGIN:VEVENT' in ical_data
        assert 'SUMMARY:Test Event' in ical_data
        assert 'DESCRIPTION:Test description' in ical_data
        assert 'LOCATION:Test location' in ical_data
        assert 'UID:test-uid-123' in ical_data
        assert 'END:VEVENT' in ical_data
        assert 'END:VCALENDAR' in ical_data

    def test_build_vevent_minimal(self, caldav_client):
        """Test building VEVENT with minimal data."""
        minimal_data = {
            'title': 'Minimal Event',
            'start_time': datetime(2026, 3, 25, 10, 0),
            'end_time': datetime(2026, 3, 25, 11, 0),
        }
        
        ical_data = caldav_client._build_vevent(minimal_data)
        
        assert 'SUMMARY:Minimal Event' in ical_data
        assert 'BEGIN:VEVENT' in ical_data
        # Should generate UID if not provided
        assert 'UID:' in ical_data

    def test_parse_vevent(self, caldav_client):
        """Test parsing iCalendar VEVENT to event dict."""
        ical_data = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:test-uid-456
DTSTART:20260325T100000
DTEND:20260325T110000
SUMMARY:Parsed Event
DESCRIPTION:Parsed description
LOCATION:Parsed location
DTSTAMP:20260324T120000Z
END:VEVENT
END:VCALENDAR"""
        
        event = caldav_client._parse_vevent(ical_data)
        
        assert event['title'] == 'Parsed Event'
        assert event['description'] == 'Parsed description'
        assert event['location'] == 'Parsed location'
        assert event['uid'] == 'test-uid-456'
        assert isinstance(event['start_time'], datetime)
        assert isinstance(event['end_time'], datetime)

    def test_parse_vevent_no_event(self, caldav_client):
        """Test parsing iCalendar without VEVENT raises error."""
        ical_data = """BEGIN:VCALENDAR
VERSION:2.0
END:VCALENDAR"""
        
        with pytest.raises(ValueError, match="No VEVENT found"):
            caldav_client._parse_vevent(ical_data)


class TestCalDAVClientFetchEvents:
    """Test fetching events from remote calendar."""

    @pytest.mark.asyncio
    async def test_fetch_events_not_connected(self, caldav_client):
        """Test fetch_events raises error when not connected."""
        start = datetime(2026, 3, 25, 0, 0)
        end = datetime(2026, 3, 26, 0, 0)
        
        with pytest.raises(CalDAVError, match="Not connected"):
            await caldav_client.fetch_events(start, end)

    @pytest.mark.asyncio
    async def test_fetch_events_success(self, caldav_client):
        """Test successful event fetching."""
        caldav_client._principal = Mock()
        
        # Mock calendar and events
        mock_calendar = Mock()
        mock_event = Mock()
        mock_event.url = "https://caldav.icloud.com/calendars/test/event1.ics"
        mock_event.data = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:event-1
DTSTART:20260325T100000
DTEND:20260325T110000
SUMMARY:Test Event 1
END:VEVENT
END:VCALENDAR"""
        mock_event.get_etag = Mock(return_value="etag-123")
        
        mock_calendar.date_search.return_value = [mock_event]
        caldav_client._principal.calendars.return_value = [mock_calendar]
        
        start = datetime(2026, 3, 25, 0, 0)
        end = datetime(2026, 3, 26, 0, 0)
        
        events = await caldav_client.fetch_events(start, end)
        
        assert len(events) == 1
        assert events[0]['title'] == 'Test Event 1'
        assert events[0]['remote_id'] == "https://caldav.icloud.com/calendars/test/event1.ics"
        assert events[0]['remote_etag'] == "etag-123"


class TestCalDAVClientCreateEvent:
    """Test creating events on remote calendar."""

    @pytest.mark.asyncio
    async def test_create_event_not_connected(self, caldav_client, sample_event_data):
        """Test create_event raises error when not connected."""
        with pytest.raises(CalDAVError, match="Not connected"):
            await caldav_client.create_event(sample_event_data)

    @pytest.mark.asyncio
    async def test_create_event_success(self, caldav_client, sample_event_data):
        """Test successful event creation."""
        caldav_client._principal = Mock()
        
        # Mock calendar
        mock_calendar = Mock()
        mock_created_event = Mock()
        mock_created_event.url = "https://caldav.icloud.com/calendars/test/new-event.ics"
        mock_created_event.get_etag = Mock(return_value="etag-new")
        
        mock_calendar.save_event.return_value = mock_created_event
        caldav_client._principal.calendars.return_value = [mock_calendar]
        
        remote_id, etag = await caldav_client.create_event(sample_event_data)
        
        assert remote_id == "https://caldav.icloud.com/calendars/test/new-event.ics"
        assert etag == "etag-new"
        mock_calendar.save_event.assert_called_once()


class TestCalDAVClientUpdateEvent:
    """Test updating events on remote calendar."""

    @pytest.mark.asyncio
    async def test_update_event_not_connected(self, caldav_client, sample_event_data):
        """Test update_event raises error when not connected."""
        with pytest.raises(CalDAVError, match="Not connected"):
            await caldav_client.update_event("remote-id", sample_event_data)

    @pytest.mark.asyncio
    async def test_update_event_etag_mismatch(self, caldav_client, sample_event_data):
        """Test update_event raises conflict on ETag mismatch."""
        caldav_client._principal = Mock()
        caldav_client._client = Mock()
        
        # Mock event with different ETag
        with patch('caldav.Event') as mock_event_class:
            mock_event = Mock()
            mock_event.get_etag.return_value = "etag-different"
            mock_event_class.return_value = mock_event
            
            with pytest.raises(CalDAVConflictError, match="ETag mismatch"):
                await caldav_client.update_event(
                    "remote-id",
                    sample_event_data,
                    if_match_etag="etag-expected"
                )


class TestCalDAVClientDeleteEvent:
    """Test deleting events from remote calendar."""

    @pytest.mark.asyncio
    async def test_delete_event_not_connected(self, caldav_client):
        """Test delete_event raises error when not connected."""
        with pytest.raises(CalDAVError, match="Not connected"):
            await caldav_client.delete_event("remote-id")

    @pytest.mark.asyncio
    async def test_delete_event_success(self, caldav_client):
        """Test successful event deletion."""
        caldav_client._principal = Mock()
        caldav_client._client = Mock()
        
        with patch('caldav.Event') as mock_event_class:
            mock_event = Mock()
            mock_event.get_etag.return_value = "etag-123"
            mock_event_class.return_value = mock_event
            
            result = await caldav_client.delete_event("remote-id", if_match_etag="etag-123")
            
            assert result is True
            mock_event.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_event_etag_mismatch(self, caldav_client):
        """Test delete_event raises conflict on ETag mismatch."""
        caldav_client._principal = Mock()
        caldav_client._client = Mock()
        
        with patch('caldav.Event') as mock_event_class:
            mock_event = Mock()
            mock_event.get_etag.return_value = "etag-different"
            mock_event_class.return_value = mock_event
            
            with pytest.raises(CalDAVConflictError, match="ETag mismatch"):
                await caldav_client.delete_event("remote-id", if_match_etag="etag-expected")
