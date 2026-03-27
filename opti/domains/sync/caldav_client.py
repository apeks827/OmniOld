"""CalDAV client for Apple Calendar and Reminders."""

import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

import caldav
from icalendar import Calendar, Event, Todo
from caldav.lib.error import AuthorizationError, NotFoundError as CalDAVNotFoundError

from opti.core.errors import ValidationError

logger = logging.getLogger(__name__)

_GENERIC_REMINDERS_LIST_NAMES = {"inbox", "reminders", "tasks", "default"}
_REMINDERS_NAME_HINTS = (
    "reminder",
    "task",
    "todo",
    "to-do",
    "напомин",
)


class CalDAVClient:
    """Simple CalDAV client for iCloud Calendar and Reminders."""

    def __init__(self, username: str, password: str, calendar_url: Optional[str] = None):
        """
        Initialize CalDAV client.
        
        Args:
            username: iCloud username (email)
            password: App-specific password
            calendar_url: Optional calendar URL (defaults to iCloud)
        """
        self.username = username
        self.password = password
        self.calendar_url = calendar_url or "https://caldav.icloud.com"
        self._client: Optional[caldav.DAVClient] = None
        self._principal: Optional[caldav.Principal] = None

    def connect(self) -> None:
        """Establish connection to CalDAV server with iCloud HTTP/2 fallback."""
        is_icloud = "caldav.icloud.com" in self.calendar_url.lower()
        
        try:
            # Try standard connection first
            self._client = caldav.DAVClient(
                url=self.calendar_url,
                username=self.username,
                password=self.password,
            )
            
            # For iCloud, force HTTP/1.1 to avoid OSError(90, 'Message too long')
            if is_icloud:
                self._client.session._disable_http2 = True
            
            self._principal = self._client.principal()
            logger.info("CalDAV connection established for %s", self.username)
        except AuthorizationError as e:
            logger.error("CalDAV authentication failed: %s", e)
            raise ValidationError("Authentication failed. Check credentials.", {"error": str(e)})
        except Exception as e:
            # If iCloud and we hit protocol/connection error, retry with explicit HTTP/1.1-only session
            error_str = str(e)
            if is_icloud and ("Message too long" in error_str or "Connection aborted" in error_str or "ProtocolError" in error_str):
                logger.warning("iCloud CalDAV initial connect failed with protocol error, retrying with HTTP/1.1-only session: %s", e)
                try:
                    # Import niquests to create HTTP/1.1-only session
                    try:
                        import niquests as requests
                    except ImportError:
                        import requests
                    
                    # Create explicit HTTP/1.1-only session
                    http1_session = requests.Session(disable_http2=True, disable_http3=True)
                    
                    # Create new client with HTTP/1.1-only session
                    self._client = caldav.DAVClient(
                        url=self.calendar_url,
                        username=self.username,
                        password=self.password,
                    )
                    # Replace session with our HTTP/1.1-only one
                    self._client.session = http1_session
                    
                    self._principal = self._client.principal()
                    logger.info("CalDAV connection established for %s (HTTP/1.1 fallback)", self.username)
                    return
                except Exception as fallback_err:
                    logger.error("iCloud CalDAV HTTP/1.1 fallback also failed: %s", fallback_err)
                    raise ValidationError("Failed to connect to CalDAV server (HTTP/1.1 fallback failed)", {"error": str(fallback_err)})
            
            logger.error("CalDAV connection failed: %s", e)
            raise ValidationError("Failed to connect to CalDAV server", {"error": str(e)})

    def disconnect(self) -> None:
        """Close CalDAV connection."""
        self._client = None
        self._principal = None
        logger.info("CalDAV connection closed")

    def list_calendars(self) -> List[Dict[str, str]]:
        """List available calendars."""
        if not self._principal:
            raise ValidationError("Not connected to CalDAV server")
        
        try:
            calendars = self._principal.calendars()
            return [
                {
                    "name": cal.name or "Unnamed",
                    "url": str(cal.url),
                }
                for cal in calendars
            ]
        except Exception as e:
            logger.error("Failed to list calendars: %s", e)
            raise ValidationError("Failed to list calendars", {"error": str(e)})

    def get_calendar(self, calendar_name: str) -> Optional[caldav.Calendar]:
        """Get calendar by name."""
        if not self._principal:
            raise ValidationError("Not connected to CalDAV server")
        
        try:
            calendars = self._principal.calendars()
            for cal in calendars:
                if cal.name == calendar_name:
                    return cal
            return None
        except Exception as e:
            logger.error("Failed to get calendar: %s", e)
            raise ValidationError("Failed to get calendar", {"error": str(e)})

    def fetch_events(
        self,
        calendar_name: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """
        Fetch events from calendar.
        
        Returns list of event dicts with keys:
        - uid: Event UID
        - title: Event summary
        - description: Event description
        - start: Start datetime
        - end: End datetime
        - location: Event location
        - all_day: Boolean
        """
        calendar = self.get_calendar(calendar_name)
        if not calendar:
            raise ValidationError(f"Calendar '{calendar_name}' not found")
        
        # Default to 90 days range
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now() + timedelta(days=60)
        
        try:
            events = calendar.date_search(start=start_date, end=end_date)
            result = []
            
            for event in events:
                try:
                    ical = Calendar.from_ical(event.data)
                    for component in ical.walk():
                        if component.name == "VEVENT":
                            result.append(self._parse_event(component))
                except Exception as e:
                    logger.warning("Failed to parse event: %s", e)
                    continue
            
            return result
        except Exception as e:
            logger.error("Failed to fetch events: %s", e)
            raise ValidationError("Failed to fetch events", {"error": str(e)})

    def create_event(
        self,
        calendar_name: str,
        title: str,
        start: datetime,
        end: datetime,
        description: Optional[str] = None,
        location: Optional[str] = None,
        all_day: bool = False,
    ) -> str:
        """
        Create event in calendar.
        
        Returns: Event UID
        """
        calendar = self.get_calendar(calendar_name)
        if not calendar:
            raise ValidationError(f"Calendar '{calendar_name}' not found")
        
        try:
            cal = Calendar()
            event = Event()
            
            event.add('summary', title)
            event.add('dtstart', start.date() if all_day else start)
            event.add('dtend', end.date() if all_day else end)
            
            if description:
                event.add('description', description)
            if location:
                event.add('location', location)
            
            # Generate UID
            import uuid
            uid = f"opti-{uuid.uuid4()}@opti.local"
            event.add('uid', uid)
            event.add('dtstamp', datetime.now())
            
            cal.add_component(event)
            
            calendar.save_event(cal.to_ical())
            logger.info("Created event '%s' in calendar '%s'", title, calendar_name)
            return uid
        except Exception as e:
            logger.error("Failed to create event: %s", e)
            raise ValidationError("Failed to create event", {"error": str(e)})

    def update_event(
        self,
        calendar_name: str,
        uid: str,
        title: Optional[str] = None,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        description: Optional[str] = None,
        location: Optional[str] = None,
    ) -> None:
        """Update existing event."""
        calendar = self.get_calendar(calendar_name)
        if not calendar:
            raise ValidationError(f"Calendar '{calendar_name}' not found")
        
        try:
            target_event = self._find_calendar_event_by_uid(calendar, uid)
            if not target_event:
                raise ValidationError(f"Event with UID '{uid}' not found")
            
            # Parse and update
            ical = Calendar.from_ical(target_event.data)
            for component in ical.walk():
                if component.name == "VEVENT":
                    if title:
                        component['summary'] = title
                    if start:
                        component['dtstart'].dt = start
                    if end:
                        component['dtend'].dt = end
                    if description is not None:
                        component['description'] = description
                    if location is not None:
                        component['location'] = location
            
            target_event.data = ical.to_ical()
            target_event.save()
            logger.info("Updated event UID '%s' in calendar '%s'", uid, calendar_name)
        except ValidationError:
            raise
        except Exception as e:
            logger.error("Failed to update event: %s", e)
            raise ValidationError("Failed to update event", {"error": str(e)})

    def delete_event(self, calendar_name: str, uid: str) -> None:
        """Delete existing event by UID."""
        calendar = self.get_calendar(calendar_name)
        if not calendar:
            raise ValidationError(f"Calendar '{calendar_name}' not found")

        try:
            target_event = self._find_calendar_event_by_uid(calendar, uid)
            if not target_event:
                raise ValidationError(f"Event with UID '{uid}' not found")
            target_event.delete()
            logger.info("Deleted event UID '%s' from calendar '%s'", uid, calendar_name)
        except ValidationError:
            raise
        except Exception as e:
            logger.error("Failed to delete event: %s", e)
            raise ValidationError("Failed to delete event", {"error": str(e)})

    def _find_calendar_event_by_uid(self, calendar: caldav.Calendar, uid: str):
        """Find raw calendar event object by VEVENT UID."""
        events = calendar.events()
        for event in events:
            ical = Calendar.from_ical(event.data)
            for component in ical.walk():
                if component.name == "VEVENT" and component.get('uid') == uid:
                    return event
        return None

    def fetch_reminders(self, list_name: str = "Inbox") -> List[Dict[str, Any]]:
        """
        Fetch reminders from list.
        
        Returns list of reminder dicts with keys:
        - uid: Reminder UID
        - title: Reminder summary
        - notes: Reminder notes
        - completed: Boolean
        - due_date: Optional due date
        """
        # For reminders, we need to access the reminders calendar
        # iCloud typically has a separate calendar for reminders
        try:
            calendars = self._principal.calendars()
            reminders_cal = None
            
            # Strategy 1: exact match
            for cal in calendars:
                if cal.name == list_name:
                    reminders_cal = cal
                    break
            
            # Strategy 2: fuzzy match for localized/generic names
            if not reminders_cal:
                list_name_lower = list_name.lower()
                for cal in calendars:
                    cal_name = cal.name or ""
                    cal_name_lower = cal_name.lower()
                    # Match generic names like "Inbox" → any calendar with "reminder"/"task" hint
                    if list_name_lower in _GENERIC_REMINDERS_LIST_NAMES:
                        if any(hint in cal_name_lower for hint in _REMINDERS_NAME_HINTS):
                            reminders_cal = cal
                            break
                    # Match localized names by substring
                    elif list_name_lower in cal_name_lower or cal_name_lower in list_name_lower:
                        reminders_cal = cal
                        break
            
            
            # Strategy 3: fallback to first calendar supporting VTODO
            if not reminders_cal:
                for cal in calendars:
                    try:
                        components = cal.get_supported_components()
                        if "VTODO" in components:
                            logger.info(
                                "Reminders list '%s' not found by name, using first VTODO-capable calendar: %s",
                                list_name,
                                cal.name,
                            )
                            reminders_cal = cal
                            break
                    except Exception as e:
                        logger.debug("Could not check supported components for %s: %s", cal.name, e)
                        continue
            
            if not reminders_cal:
                available = [cal.name for cal in calendars]
                raise ValidationError(
                    f"Reminders list '{list_name}' not found",
                    {"available_calendars": available},
                )
            
            # Fetch todos with fallback for iCloud 500 errors
            try:
                todos = reminders_cal.todos(include_completed=False)
            except Exception as e:
                logger.warning(
                    "calendar.todos() failed for '%s': %s. Trying get_objects() fallback.",
                    reminders_cal.name,
                    e,
                )
                try:
                    # Fallback: use get_objects_by_sync_token which uses a different CalDAV path
                    # This may work when calendar-query REPORT fails
                    collection = reminders_cal.get_objects_by_sync_token(load_objects=True)
                    todos = [obj for obj in collection if hasattr(obj, 'icalendar_component')]
                except Exception as fallback_err:
                    logger.error("Fallback get_objects() also failed: %s", fallback_err)
                    raise ValidationError(
                        "Failed to fetch reminders from calendar",
                        {"calendar": reminders_cal.name, "error": str(fallback_err)},
                    )
            
            result = []
            for todo in todos:
                try:
                    ical = Calendar.from_ical(todo.data)
                    for component in ical.walk():
                        if component.name == "VTODO":
                            result.append(self._parse_todo(component))
                except Exception as e:
                    logger.warning("Failed to parse reminder: %s", e)
                    continue
            
            return result
        except ValidationError:
            raise
        except Exception as e:
            logger.error("Failed to fetch reminders: %s", e)
            raise ValidationError("Failed to fetch reminders", {"error": str(e)})

    def _parse_event(self, component: Event) -> Dict[str, Any]:
        """Parse iCalendar event component."""
        return {
            "uid": str(component.get('uid', '')),
            "title": str(component.get('summary', 'Untitled')),
            "description": str(component.get('description', '')),
            "start": component.get('dtstart').dt if component.get('dtstart') else None,
            "end": component.get('dtend').dt if component.get('dtend') else None,
            "location": str(component.get('location', '')),
            "all_day": isinstance(component.get('dtstart').dt if component.get('dtstart') else None, datetime) is False,
        }

    def _parse_todo(self, component: Todo) -> Dict[str, Any]:
        """Parse iCalendar todo component."""
        return {
            "uid": str(component.get('uid', '')),
            "title": str(component.get('summary', 'Untitled')),
            "notes": str(component.get('description', '')),
            "completed": component.get('status', '').upper() == 'COMPLETED',
            "due_date": component.get('due').dt if component.get('due') else None,
        }
