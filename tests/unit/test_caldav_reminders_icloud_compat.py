"""Focused tests for iCloud reminders compatibility logic."""

from unittest.mock import Mock

import pytest

from opti.core.errors import ValidationError
from opti.domains.sync.caldav_client import CalDAVClient


def _make_vtodo(summary: str = "Test reminder", status: str = "NEEDS-ACTION") -> bytes:
    return (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "BEGIN:VTODO\r\n"
        "UID:test-uid\r\n"
        f"SUMMARY:{summary}\r\n"
        f"STATUS:{status}\r\n"
        "END:VTODO\r\n"
        "END:VCALENDAR\r\n"
    ).encode()


def test_fetch_reminders_matches_localized_reminders_calendar_for_generic_inbox_request():
    client = CalDAVClient("test@icloud.com", "app-password")

    work_calendar = Mock()
    work_calendar.name = "omni"
    work_calendar.get_supported_components.return_value = ["VEVENT"]

    reminders_calendar = Mock()
    reminders_calendar.name = "Напоминания ⚠️"
    reminders_calendar.todos.return_value = [Mock(data=_make_vtodo("Buy milk"))]

    principal = Mock()
    principal.calendars.return_value = [work_calendar, reminders_calendar]
    client._principal = principal

    reminders = client.fetch_reminders("Inbox")

    assert [item["title"] for item in reminders] == ["Buy milk"]
    reminders_calendar.todos.assert_called_once_with(include_completed=False)


def test_fetch_reminders_falls_back_to_vtodo_capable_calendar_when_name_not_found():
    client = CalDAVClient("test@icloud.com", "app-password")

    calendar_only = Mock()
    calendar_only.name = "omni"
    calendar_only.get_supported_components.return_value = ["VEVENT"]

    reminders_calendar = Mock()
    reminders_calendar.name = "List A"
    reminders_calendar.get_supported_components.return_value = ["VTODO"]
    reminders_calendar.todos.return_value = [Mock(data=_make_vtodo("Pay bills"))]

    principal = Mock()
    principal.calendars.return_value = [calendar_only, reminders_calendar]
    client._principal = principal

    reminders = client.fetch_reminders("Inbox")

    assert [item["title"] for item in reminders] == ["Pay bills"]
    reminders_calendar.todos.assert_called_once_with(include_completed=False)


def test_fetch_reminders_uses_get_objects_fallback_when_todos_call_fails():
    client = CalDAVClient("test@icloud.com", "app-password")

    reminders_calendar = Mock()
    reminders_calendar.name = "Напоминания ⚠️"
    reminders_calendar.todos.side_effect = Exception("500 Internal Server Error")
    reminders_calendar.get_objects_by_sync_token.return_value = [Mock(data=_make_vtodo("Fallback reminder"), icalendar_component=object())]

    principal = Mock()
    principal.calendars.return_value = [reminders_calendar]
    client._principal = principal

    reminders = client.fetch_reminders("Напоминания ⚠️")

    assert [item["title"] for item in reminders] == ["Fallback reminder"]
    reminders_calendar.todos.assert_called_once_with(include_completed=False)
    reminders_calendar.get_objects_by_sync_token.assert_called_once_with(load_objects=True)


def test_fetch_reminders_raises_validation_error_with_available_lists_when_not_found():
    client = CalDAVClient("test@icloud.com", "app-password")

    calendar_only = Mock()
    calendar_only.name = "omni"
    calendar_only.get_supported_components.return_value = ["VEVENT"]

    principal = Mock()
    principal.calendars.return_value = [calendar_only]
    client._principal = principal

    with pytest.raises(ValidationError) as exc_info:
        client.fetch_reminders("Inbox")

    assert "Reminders list 'Inbox' not found" in exc_info.value.message
    assert exc_info.value.details["available_calendars"] == ["omni"]


def test_fetch_reminders_surfaces_failure_when_todos_and_get_objects_both_fail():
    client = CalDAVClient("test@icloud.com", "app-password")

    reminders_calendar = Mock()
    reminders_calendar.name = "Напоминания ⚠️"
    reminders_calendar.todos.side_effect = Exception("500 Internal Server Error")
    reminders_calendar.get_objects_by_sync_token.side_effect = Exception("sync-collection failed")

    principal = Mock()
    principal.calendars.return_value = [reminders_calendar]
    client._principal = principal

    with pytest.raises(ValidationError) as exc_info:
        client.fetch_reminders("Напоминания ⚠️")

    assert exc_info.value.message == "Failed to fetch reminders from calendar"
    assert exc_info.value.details["calendar"] == "Напоминания ⚠️"
    assert "sync-collection failed" in exc_info.value.details["error"]
