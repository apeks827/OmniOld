"""CalDAV client for iCloud Calendar integration.

This module provides async CalDAV client for bidirectional sync with Apple Calendar.
"""

import logging
from datetime import datetime
from typing import Optional

import caldav
from icalendar import Calendar, Event

logger = logging.getLogger(__name__)


class CalDAVError(Exception):
    """Base exception for CalDAV operations."""
    pass


class CalDAVNetworkError(CalDAVError):
    """Network-related CalDAV error."""
    pass


class CalDAVAuthError(CalDAVError):
    """Authentication error."""
    pass


class CalDAVConflictError(CalDAVError):
    """Conflict error (412 Precondition Failed)."""
    pass


class CalDAVClient:
    """Async CalDAV client for iCloud Calendar.
    
    Handles authentication, event fetching, and CRUD operations on remote calendar.
    """

    def __init__(self, server_url: str, username: str, password: str):
        """Initialize CalDAV client.
        
        Args:
            server_url: CalDAV server URL (e.g., https://caldav.icloud.com)
            username: Apple ID email
            password: App-specific password
        """
        self.server_url = server_url
        self.username = username
        self.password = password
        self._client: Optional[caldav.DAVClient] = None
        self._principal: Optional[caldav.Principal] = None
        self._calendar: Optional[caldav.Calendar] = None

    async def connect(self) -> bool:
        """Authenticate and establish connection to CalDAV server.
        
        Returns:
            True if connection successful
            
        Raises:
            CalDAVAuthError: If authentication fails
            CalDAVNetworkError: If network error occurs
        """
        try:
            logger.info(f"Connecting to CalDAV server: {self.server_url}")

            # Create DAV client
            self._client = caldav.DAVClient(
                url=self.server_url,
                username=self.username,
                password=self.password
            )

            # Get principal (authenticates)
            self._principal = self._client.principal()

            logger.info(f"Successfully connected as: {self.username}")
            return True

        except caldav.lib.error.AuthorizationError as e:
            logger.error(f"Authentication failed: {e}")
            raise CalDAVAuthError(f"Authentication failed: {e}") from e
        except Exception as e:
            logger.error(f"Network error during connection: {e}")
            raise CalDAVNetworkError(f"Connection failed: {e}") from e

    async def fetch_events(
        self,
        start_date: datetime,
        end_date: datetime,
        calendar_name: Optional[str] = None
    ) -> list[dict]:
        """Fetch events from remote calendar within date range.
        
        Args:
            start_date: Start of date range
            end_date: End of date range
            calendar_name: Optional calendar name filter
            
        Returns:
            List of event dictionaries with parsed VEVENT data
            
        Raises:
            CalDAVNetworkError: If fetch fails
        """
        if not self._principal:
            raise CalDAVError("Not connected. Call connect() first.")

        try:
            logger.info(f"Fetching events from {start_date} to {end_date}")

            # Get calendar
            calendar = await self._get_calendar(calendar_name)

            # Search events in date range
            events = calendar.date_search(
                start=start_date,
                end=end_date,
                expand=True
            )

            parsed_events = []
            for event in events:
                try:
                    parsed = self._parse_vevent(event.data)
                    parsed['remote_id'] = event.url
                    parsed['remote_etag'] = event.get_etag() if hasattr(event, 'get_etag') else None
                    parsed_events.append(parsed)
                except Exception as e:
                    logger.warning(f"Failed to parse event: {e}")
                    continue

            logger.info(f"Fetched {len(parsed_events)} events")
            return parsed_events

        except Exception as e:
            logger.error(f"Failed to fetch events: {e}")
            raise CalDAVNetworkError(f"Fetch failed: {e}") from e

    async def create_event(self, event_data: dict, calendar_name: Optional[str] = None) -> tuple[str, str]:
        """Create event on remote calendar.
        
        Args:
            event_data: Event data dictionary
            calendar_name: Optional calendar name
            
        Returns:
            Tuple of (remote_id, etag)
            
        Raises:
            CalDAVNetworkError: If creation fails
        """
        if not self._principal:
            raise CalDAVError("Not connected. Call connect() first.")

        try:
            logger.info(f"Creating event: {event_data.get('title', 'Untitled')}")

            # Get calendar
            calendar = await self._get_calendar(calendar_name)

            # Build VEVENT
            ical_data = self._build_vevent(event_data)

            # Create event
            event = calendar.save_event(ical_data)

            remote_id = event.url
            etag = event.get_etag() if hasattr(event, 'get_etag') else None

            logger.info(f"Created event with remote_id: {remote_id}")
            return remote_id, etag

        except Exception as e:
            logger.error(f"Failed to create event: {e}")
            raise CalDAVNetworkError(f"Create failed: {e}") from e

    async def update_event(
        self,
        remote_id: str,
        event_data: dict,
        if_match_etag: Optional[str] = None
    ) -> str:
        """Update event on remote calendar.
        
        Args:
            remote_id: Remote event URL/ID
            event_data: Updated event data
            if_match_etag: Optional ETag for conflict detection
            
        Returns:
            New ETag
            
        Raises:
            CalDAVConflictError: If ETag mismatch (412)
            CalDAVNetworkError: If update fails
        """
        if not self._principal:
            raise CalDAVError("Not connected. Call connect() first.")

        try:
            logger.info(f"Updating event: {remote_id}")

            # Get event object
            event = caldav.Event(client=self._client, url=remote_id)
            event.load()

            # Check ETag if provided
            if if_match_etag:
                current_etag = event.get_etag() if hasattr(event, 'get_etag') else None
                if current_etag and current_etag != if_match_etag:
                    raise CalDAVConflictError(f"ETag mismatch: expected {if_match_etag}, got {current_etag}")

            # Build updated VEVENT
            ical_data = self._build_vevent(event_data)

            # Update event
            event.data = ical_data
            event.save()

            new_etag = event.get_etag() if hasattr(event, 'get_etag') else None

            logger.info(f"Updated event, new ETag: {new_etag}")
            return new_etag

        except CalDAVConflictError:
            raise
        except Exception as e:
            logger.error(f"Failed to update event: {e}")
            raise CalDAVNetworkError(f"Update failed: {e}") from e

    async def delete_event(
        self,
        remote_id: str,
        if_match_etag: Optional[str] = None
    ) -> bool:
        """Delete event from remote calendar.
        
        Args:
            remote_id: Remote event URL/ID
            if_match_etag: Optional ETag for conflict detection
            
        Returns:
            True if deleted successfully
            
        Raises:
            CalDAVConflictError: If ETag mismatch (412)
            CalDAVNetworkError: If deletion fails
        """
        if not self._principal:
            raise CalDAVError("Not connected. Call connect() first.")

        try:
            logger.info(f"Deleting event: {remote_id}")

            # Get event object
            event = caldav.Event(client=self._client, url=remote_id)
            event.load()

            # Check ETag if provided
            if if_match_etag:
                current_etag = event.get_etag() if hasattr(event, 'get_etag') else None
                if current_etag and current_etag != if_match_etag:
                    raise CalDAVConflictError(f"ETag mismatch: expected {if_match_etag}, got {current_etag}")

            # Delete event
            event.delete()

            logger.info(f"Deleted event: {remote_id}")
            return True

        except CalDAVConflictError:
            raise
        except Exception as e:
            logger.error(f"Failed to delete event: {e}")
            raise CalDAVNetworkError(f"Delete failed: {e}") from e

    async def disconnect(self) -> None:
        """Cleanup and disconnect from CalDAV server."""
        logger.info("Disconnecting from CalDAV server")
        self._client = None
        self._principal = None
        self._calendar = None

    async def _get_calendar(self, calendar_name: Optional[str] = None) -> caldav.Calendar:
        """Get calendar by name or return default.
        
        Args:
            calendar_name: Optional calendar name
            
        Returns:
            Calendar object
        """
        if self._calendar:
            return self._calendar

        calendars = self._principal.calendars()

        if not calendars:
            raise CalDAVError("No calendars found")

        if calendar_name:
            for cal in calendars:
                if cal.name == calendar_name:
                    self._calendar = cal
                    return cal
            raise CalDAVError(f"Calendar '{calendar_name}' not found")

        # Return first calendar
        self._calendar = calendars[0]
        return self._calendar

    def _build_vevent(self, event_data: dict) -> str:
        """Convert event data to iCalendar VEVENT format.
        
        Args:
            event_data: Event dictionary with keys:
                - title: str
                - start_time: datetime
                - end_time: datetime
                - description: Optional[str]
                - location: Optional[str]
                
        Returns:
            iCalendar string
        """
        cal = Calendar()
        cal.add('prodid', '-//Opti//CalDAV Sync//EN')
        cal.add('version', '2.0')

        event = Event()
        event.add('summary', event_data['title'])
        event.add('dtstart', event_data['start_time'])
        event.add('dtend', event_data['end_time'])

        if event_data.get('description'):
            event.add('description', event_data['description'])

        if event_data.get('location'):
            event.add('location', event_data['location'])

        # Add UID if provided, otherwise generate
        if event_data.get('uid'):
            event.add('uid', event_data['uid'])
        else:
            import uuid
            event.add('uid', str(uuid.uuid4()))

        event.add('dtstamp', datetime.utcnow())

        cal.add_component(event)

        return cal.to_ical().decode('utf-8')

    def _parse_vevent(self, ical_data: str) -> dict:
        """Parse iCalendar VEVENT to event dictionary.
        
        Args:
            ical_data: iCalendar string
            
        Returns:
            Event dictionary
        """
        cal = Calendar.from_ical(ical_data)

        for component in cal.walk():
            if component.name == "VEVENT":
                return {
                    'title': str(component.get('summary', '')),
                    'start_time': component.get('dtstart').dt,
                    'end_time': component.get('dtend').dt,
                    'description': str(component.get('description', '')),
                    'location': str(component.get('location', '')),
                    'uid': str(component.get('uid', ''))
                }

        raise ValueError("No VEVENT found in iCalendar data")
