"""iOS sync service - orchestrates CalDAV sync operations."""

import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
import base64
import hashlib

import aiosqlite

from opti.domains.sync.models import (
    ServiceType,
    SyncType,
    SyncHistoryStatus,
    SyncResult,
)
from opti.domains.sync.repository import SyncRepository
from opti.domains.sync.caldav_client import CalDAVClient
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.calendar.service import CalendarService
from opti.domains.inbox.repository import InboxRepository
from opti.domains.inbox.service import InboxService
from opti.core.errors import ValidationError, NotFoundError
from opti.core.config import settings

logger = logging.getLogger(__name__)


class SyncService:
    """Service for iOS ecosystem sync operations."""

    def _create_caldav_client(self, username: str, password: str) -> CalDAVClient:
        """Factory method to create CalDAV client. Isolated for test patching."""
        return CalDAVClient(username, password)

    def __init__(
        self,
        sync_repo: SyncRepository,
        calendar_repo: CalendarRepository,
        inbox_repo: InboxRepository,
    ):
        self.sync_repo = sync_repo
        self.calendar_repo = calendar_repo
        self.inbox_repo = inbox_repo
        # Generate proper Fernet key from secret_key
        key_material = hashlib.sha256(settings.secret_key.encode()).digest()
        fernet_key = base64.urlsafe_b64encode(key_material)
        self._cipher = Fernet(fernet_key)

    def _encrypt_credentials(self, data: Dict[str, Any]) -> str:
        """Encrypt credentials for storage."""
        json_data = json.dumps(data)
        encrypted = self._cipher.encrypt(json_data.encode())
        return encrypted.decode()

    def _decrypt_credentials(self, encrypted_data: str) -> Dict[str, Any]:
        """Decrypt stored credentials."""
        decrypted = self._cipher.decrypt(encrypted_data.encode())
        return json.loads(decrypted.decode())

    async def configure_calendar_sync(
        self,
        username: str,
        password: str,
        calendar_name: str = "Opti",
        sync_time_range_days: int = 90,
        enabled: bool = True,
    ) -> Dict[str, Any]:
        """Configure Apple Calendar sync."""
        # Validate credentials and selected calendar by attempting connection
        client = self._create_caldav_client(username, password)
        try:
            client.connect()
            calendars = client.list_calendars()
            if not any(cal.get("name") == calendar_name for cal in calendars):
                raise ValidationError(
                    f"Calendar '{calendar_name}' not found",
                    {
                        "calendar_name": calendar_name,
                        "available_calendars": [cal.get("name") for cal in calendars],
                    },
                )
        except ValidationError as e:
            raise ValidationError(f"Failed to validate credentials: {e.message}")
        finally:
            try:
                client.disconnect()
            except Exception:
                pass

        # Encrypt and store config
        config_data = {
            "username": username,
            "password_encrypted": self._encrypt_credentials({"password": password}),
            "calendar_name": calendar_name,
            "sync_time_range_days": sync_time_range_days,
        }

        existing = await self.sync_repo.get_config(ServiceType.APPLE_CALENDAR)
        if existing:
            config = await self.sync_repo.update_config(
                ServiceType.APPLE_CALENDAR,
                config_data=json.dumps(config_data),
                enabled=enabled,
            )
        else:
            config = await self.sync_repo.create_config(
                ServiceType.APPLE_CALENDAR,
                config_data=json.dumps(config_data),
                enabled=enabled,
            )

        return {
            "service_type": "apple_calendar",
            "enabled": config.enabled,
            "calendar_name": calendar_name,
            "configured_at": config.updated_at.isoformat(),
        }

    async def configure_reminders_sync(
        self,
        username: str,
        password: str,
        reminders_list: str = "Inbox",
        enabled: bool = True,
    ) -> Dict[str, Any]:
        """Configure Apple Reminders sync."""
        # Validate credentials and selected reminders list
        client = self._create_caldav_client(username, password)
        try:
            client.connect()
            client.fetch_reminders(reminders_list)
        except ValidationError as e:
            raise ValidationError(f"Failed to validate credentials: {e.message}")
        except Exception as e:
            raise ValidationError("Failed to validate credentials: reminders list validation failed", {"error": str(e)})
        finally:
            try:
                client.disconnect()
            except Exception:
                pass

        # Encrypt and store config
        config_data = {
            "username": username,
            "password_encrypted": self._encrypt_credentials({"password": password}),
            "reminders_list": reminders_list,
        }

        existing = await self.sync_repo.get_config(ServiceType.APPLE_REMINDERS)
        if existing:
            config = await self.sync_repo.update_config(
                ServiceType.APPLE_REMINDERS,
                config_data=json.dumps(config_data),
                enabled=enabled,
            )
        else:
            config = await self.sync_repo.create_config(
                ServiceType.APPLE_REMINDERS,
                config_data=json.dumps(config_data),
                enabled=enabled,
            )

        return {
            "service_type": "apple_reminders",
            "enabled": config.enabled,
            "reminders_list": reminders_list,
            "configured_at": config.updated_at.isoformat(),
        }

    async def sync_calendar(
        self,
        sync_type: SyncType = SyncType.MANUAL,
        correlation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Sync Apple Calendar with Opti calendar_slots.
        
        MVP behavior:
        - Import Apple Calendar events → Opti calendar_slots (read-only in Opti)
        - Export Opti calendar_slots → Apple Calendar (bidirectional)
        """
        config = await self.sync_repo.get_config(ServiceType.APPLE_CALENDAR)
        if not config:
            raise NotFoundError("Apple Calendar sync not configured")

        if not config.enabled:
            raise ValidationError("Apple Calendar sync is disabled")

        # Create sync history record
        history = await self.sync_repo.create_history(
            ServiceType.APPLE_CALENDAR,
            sync_type,
            correlation_id,
        )

        result = SyncResult()
        start_time = datetime.now()

        try:
            # Decrypt credentials
            config_dict = json.loads(config.config_data)
            username = config_dict["username"]
            password_data = self._decrypt_credentials(config_dict["password_encrypted"])
            password = password_data["password"]
            calendar_name = config_dict.get("calendar_name", "Opti")
            sync_range_days = config_dict.get("sync_time_range_days", 90)

            # Connect to CalDAV
            client = self._create_caldav_client(username, password)
            client.connect()

            # Fetch events from Apple Calendar
            start_date = datetime.now() - timedelta(days=30)
            end_date = datetime.now() + timedelta(days=sync_range_days)
            events = client.fetch_events(calendar_name, start_date, end_date)
            result.events_fetched = len(events)

            # Import events to Opti (read-only)
            calendar_service = CalendarService(self.calendar_repo)
            for event in events:
                try:
                    # Check if already imported by external_id first
                    existing_slot = await self.calendar_repo.get_slot_by_external_id(event.get("uid"))
                    if existing_slot:
                        result.events_skipped += 1
                        continue

                    # Fallback duplicate check by title/time for legacy rows without external_id
                    existing_slots = await self.calendar_repo.list_slots(
                        start_date=event["start"],
                        end_date=event["end"],
                        limit=1000,
                    )
                    duplicate = any(
                        slot.title == event["title"] and slot.start_time == event["start"]
                        for slot in existing_slots
                    )
                    if duplicate:
                        result.events_skipped += 1
                        continue

                    # Import event as calendar slot (read-only in Opti)
                    imported_slot = await calendar_service.create_slot(
                        title=event["title"],
                        start_time=event["start"],
                        end_time=event["end"],
                        description=event.get("description"),
                        location=event.get("location"),
                        all_day=event.get("all_day", False),
                    )
                    # Mark imported slot with Apple sync metadata
                    await self.calendar_repo.update_slot(
                        imported_slot.id,
                        external_id=event.get("uid"),
                        sync_status='synced',
                        last_sync_at=datetime.now(),
                        sync_direction='from_external',
                    )
                    result.events_imported += 1
                except Exception as e:
                    logger.warning("Failed to import event '%s': %s", event.get("title"), e)
                    result.errors.append({
                        "event_title": event.get("title"),
                        "error": str(e),
                    })

            # Export Opti slots to Apple Calendar (bidirectional sync)
            # Get all Opti slots that need syncing (not synced or pending)
            all_slots = await self.calendar_repo.list_slots(
                start_date=start_date,
                end_date=end_date,
                limit=10000,
            )
            
            for slot in all_slots:
                try:
                    # Skip slots imported from Apple (read-only)
                    if slot.sync_direction == 'from_external':
                        continue
                    
                    # Skip already-synced exported slots unless a local edit marked them pending/failed.
                    if slot.external_id and slot.sync_status not in {'pending', 'failed', 'not_synced'}:
                        continue
                    
                    # Create or update in Apple Calendar
                    if slot.external_id:
                        # Update existing event
                        client.update_event(
                            calendar_name=calendar_name,
                            uid=slot.external_id,
                            title=slot.title,
                            start=slot.start_time,
                            end=slot.end_time,
                            description=slot.description,
                            location=slot.location,
                        )
                        result.events_updated += 1
                    else:
                        # Create new event
                        uid = client.create_event(
                            calendar_name=calendar_name,
                            title=slot.title,
                            start=slot.start_time,
                            end=slot.end_time,
                            description=slot.description,
                            location=slot.location,
                            all_day=slot.all_day,
                        )
                        # Update slot with external_id
                        await self.calendar_repo.update_slot(
                            slot.id,
                            external_id=uid,
                        )
                        result.events_pushed += 1
                    
                    # Mark as synced
                    await self.calendar_repo.update_sync_status(
                        slot.id,
                        sync_status='synced',
                        last_sync_at=datetime.now(),
                    )
                    
                except Exception as e:
                    logger.warning("Failed to export slot '%s': %s", slot.title, e)
                    await self.calendar_repo.update_sync_status(
                        slot.id,
                        sync_status='failed',
                        sync_error=str(e),
                    )
                    result.errors.append({
                        "slot_id": slot.id,
                        "slot_title": slot.title,
                        "error": str(e),
                    })

            client.disconnect()

            # Update sync history
            duration = int((datetime.now() - start_time).total_seconds())
            await self.sync_repo.update_history(
                history.id,
                status=SyncHistoryStatus.SUCCESS,
                duration_seconds=duration,
                result_data=json.dumps({
                    "events_fetched": result.events_fetched,
                    "events_imported": result.events_imported,
                    "events_pushed": result.events_pushed,
                    "events_updated": result.events_updated,
                    "events_skipped": result.events_skipped,
                    "errors": result.errors,
                }),
            )

            # Update config last_sync_at
            await self.sync_repo.update_config(
                ServiceType.APPLE_CALENDAR,
                last_sync_at=datetime.now(),
            )

            return {
                "success": True,
                "sync_id": history.id,
                "service_type": "apple_calendar",
                "status": "success",
                "started_at": start_time.isoformat(),
                "completed_at": datetime.now().isoformat(),
                "duration_seconds": duration,
                "result": {
                    "events_fetched": result.events_fetched,
                    "events_imported": result.events_imported,
                    "events_pushed": result.events_pushed,
                    "events_updated": result.events_updated,
                    "events_skipped": result.events_skipped,
                    "errors": result.errors,
                },
            }

        except Exception as e:
            logger.error("Calendar sync failed: %s", e, exc_info=True)
            duration = int((datetime.now() - start_time).total_seconds())
            
            await self.sync_repo.update_history(
                history.id,
                status=SyncHistoryStatus.FAILED,
                error_code="sync_failed",
                error_message=str(e),
                duration_seconds=duration,
            )

            return {
                "success": False,
                "sync_id": history.id,
                "service_type": "apple_calendar",
                "status": "failed",
                "duration_seconds": duration,
                "error": {
                    "code": "sync_failed",
                    "message": "Calendar sync failed",
                    "details": str(e),
                },
            }

    async def sync_reminders(
        self,
        sync_type: SyncType = SyncType.MANUAL,
        correlation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Sync Apple Reminders with Opti inbox_items.
        
        MVP behavior:
        - Import Apple Reminders → Opti inbox_items (read-only in Opti)
        """
        config = await self.sync_repo.get_config(ServiceType.APPLE_REMINDERS)
        if not config:
            raise NotFoundError("Apple Reminders sync not configured")

        if not config.enabled:
            raise ValidationError("Apple Reminders sync is disabled")

        # Create sync history record
        history = await self.sync_repo.create_history(
            ServiceType.APPLE_REMINDERS,
            sync_type,
            correlation_id,
        )

        result = SyncResult()
        start_time = datetime.now()

        try:
            # Decrypt credentials
            config_dict = json.loads(config.config_data)
            username = config_dict["username"]
            password_data = self._decrypt_credentials(config_dict["password_encrypted"])
            password = password_data["password"]
            reminders_list = config_dict.get("reminders_list", "Inbox")

            # Connect to CalDAV
            client = self._create_caldav_client(username, password)
            client.connect()

            # Fetch reminders
            reminders = client.fetch_reminders(reminders_list)
            result.reminders_fetched = len(reminders)

            # Import incomplete reminders to inbox
            for reminder in reminders:
                try:
                    # Skip completed reminders
                    if reminder.get("completed"):
                        result.reminders_skipped += 1
                        continue

                    # Check if already imported by external_id first
                    existing_items = await self.inbox_repo.list_items(limit=1000)
                    duplicate_by_external_id = any(
                        item.external_id == reminder.get("uid")
                        for item in existing_items
                        if item.external_id
                    )
                    
                    if duplicate_by_external_id:
                        result.reminders_skipped += 1
                        continue

                    # Fallback duplicate check by title for legacy rows without external_id
                    duplicate_by_title = any(
                        item.text == reminder["title"] and not item.external_id
                        for item in existing_items
                    )
                    
                    if duplicate_by_title:
                        result.reminders_skipped += 1
                        continue

                    # Import reminder as inbox item with full sync metadata
                    await self.inbox_repo.create_item(
                        text=reminder["title"],
                        source="apple_reminders",
                        external_id=reminder.get("uid"),
                        sync_status='synced',
                        last_sync_at=datetime.now(),
                        sync_direction='from_external',
                    )
                    result.reminders_imported += 1
                except Exception as e:
                    logger.warning("Failed to import reminder '%s': %s", reminder.get("title"), e)
                    result.errors.append({
                        "reminder_title": reminder.get("title"),
                        "error": str(e),
                    })

            client.disconnect()

            # Update sync history
            duration = int((datetime.now() - start_time).total_seconds())
            await self.sync_repo.update_history(
                history.id,
                status=SyncHistoryStatus.SUCCESS,
                duration_seconds=duration,
                result_data=json.dumps({
                    "reminders_fetched": result.reminders_fetched,
                    "reminders_imported": result.reminders_imported,
                    "reminders_skipped": result.reminders_skipped,
                    "errors": result.errors,
                }),
            )

            # Update config last_sync_at
            await self.sync_repo.update_config(
                ServiceType.APPLE_REMINDERS,
                last_sync_at=datetime.now(),
            )

            return {
                "sync_id": history.id,
                "service_type": "apple_reminders",
                "status": "success",
                "duration_seconds": duration,
                "result": {
                    "reminders_fetched": result.reminders_fetched,
                    "reminders_imported": result.reminders_imported,
                    "reminders_skipped": result.reminders_skipped,
                    "errors": result.errors,
                },
            }

        except Exception as e:
            logger.error("Reminders sync failed: %s", e, exc_info=True)
            duration = int((datetime.now() - start_time).total_seconds())
            
            await self.sync_repo.update_history(
                history.id,
                status=SyncHistoryStatus.FAILED,
                error_code="sync_failed",
                error_message=str(e),
                duration_seconds=duration,
            )

            return {
                "sync_id": history.id,
                "service_type": "apple_reminders",
                "status": "failed",
                "duration_seconds": duration,
                "error": {
                    "code": "sync_failed",
                    "message": str(e),
                },
            }

    async def update_sync_config(
        self,
        service_type: ServiceType,
        enabled: bool,
    ) -> Dict[str, Any]:
        """Update existing sync configuration."""
        config = await self.sync_repo.update_config(service_type, enabled=enabled)
        return {
            "service_type": service_type.value,
            "enabled": config.enabled,
            "updated_at": config.updated_at.isoformat(),
        }

    async def delete_sync_config(self, service_type: ServiceType) -> None:
        """Delete sync configuration for a service."""
        await self.sync_repo.delete_config(service_type)

    async def _build_service_stats(self, service_type: ServiceType) -> Dict[str, Any]:
        """Build aggregate stats for a sync service."""
        total_syncs = await self.sync_repo.count_history(service_type=service_type)
        successful_syncs = await self.sync_repo.count_history(
            service_type=service_type,
            status=SyncHistoryStatus.SUCCESS,
        )
        failed_syncs = await self.sync_repo.count_history(
            service_type=service_type,
            status=SyncHistoryStatus.FAILED,
        )
        success_rate = round((successful_syncs / total_syncs) * 100, 1) if total_syncs else 0.0
        return {
            "total_syncs": total_syncs,
            "successful_syncs": successful_syncs,
            "failed_syncs": failed_syncs,
            "success_rate": success_rate,
        }

    async def get_sync_status(self) -> Dict[str, Any]:
        """Get current sync status for all services, matching Stage 10 API contract."""
        calendar_config = await self.sync_repo.get_config(ServiceType.APPLE_CALENDAR)
        reminders_config = await self.sync_repo.get_config(ServiceType.APPLE_REMINDERS)

        calendar_history = await self.sync_repo.list_history(
            service_type=ServiceType.APPLE_CALENDAR,
            limit=1,
        )
        reminders_history = await self.sync_repo.list_history(
            service_type=ServiceType.APPLE_REMINDERS,
            limit=1,
        )

        calendar_latest = calendar_history[0] if calendar_history else None
        reminders_latest = reminders_history[0] if reminders_history else None

        return {
            "calendar": {
                "enabled": calendar_config.enabled if calendar_config else False,
                "last_sync_at": calendar_config.last_sync_at.isoformat() if calendar_config and calendar_config.last_sync_at else None,
                "sync_status": calendar_latest.status.value if calendar_latest else ("not_configured" if not calendar_config else None),
                "next_scheduled_sync": None,
                "stats": await self._build_service_stats(ServiceType.APPLE_CALENDAR),
                "last_error": {
                    "timestamp": calendar_latest.completed_at.isoformat() if calendar_latest and calendar_latest.completed_at else None,
                    "error_code": calendar_latest.error_code,
                    "message": calendar_latest.error_message,
                } if calendar_latest and calendar_latest.status == SyncHistoryStatus.FAILED else None,
            },
            "reminders": {
                "enabled": reminders_config.enabled if reminders_config else False,
                "last_sync_at": reminders_config.last_sync_at.isoformat() if reminders_config and reminders_config.last_sync_at else None,
                "sync_status": reminders_latest.status.value if reminders_latest else ("not_configured" if not reminders_config else None),
                "next_scheduled_sync": None,
                "stats": await self._build_service_stats(ServiceType.APPLE_REMINDERS),
                "last_error": {
                    "timestamp": reminders_latest.completed_at.isoformat() if reminders_latest and reminders_latest.completed_at else None,
                    "error_code": reminders_latest.error_code,
                    "message": reminders_latest.error_message,
                } if reminders_latest and reminders_latest.status == SyncHistoryStatus.FAILED else None,
            },
        }

    async def get_sync_stats(self) -> Dict[str, Any]:
        """Get aggregated sync statistics."""
        return {
            "calendar": await self._build_service_stats(ServiceType.APPLE_CALENDAR),
            "reminders": await self._build_service_stats(ServiceType.APPLE_REMINDERS),
        }

    async def get_sync_config(self) -> Dict[str, Any]:
        """Get current sync configuration, matching Stage 10 API contract."""
        calendar_config = await self.sync_repo.get_config(ServiceType.APPLE_CALENDAR)
        reminders_config = await self.sync_repo.get_config(ServiceType.APPLE_REMINDERS)

        calendar_history = await self.sync_repo.list_history(
            service_type=ServiceType.APPLE_CALENDAR,
            limit=1,
        )
        reminders_history = await self.sync_repo.list_history(
            service_type=ServiceType.APPLE_REMINDERS,
            limit=1,
        )

        calendar_payload = json.loads(calendar_config.config_data) if calendar_config else {}
        reminders_payload = json.loads(reminders_config.config_data) if reminders_config else {}

        return {
            "calendar": {
                "enabled": calendar_config.enabled if calendar_config else False,
                "configured": calendar_config is not None,
                "calendar_name": calendar_payload.get("calendar_name") if calendar_config else None,
                "last_sync_at": calendar_config.last_sync_at.isoformat() if calendar_config and calendar_config.last_sync_at else None,
                "sync_status": calendar_history[0].status.value if calendar_history else "not_configured",
            },
            "reminders": {
                "enabled": reminders_config.enabled if reminders_config else False,
                "configured": reminders_config is not None,
                "reminders_list": reminders_payload.get("reminders_list") if reminders_config else None,
                "last_sync_at": reminders_config.last_sync_at.isoformat() if reminders_config and reminders_config.last_sync_at else None,
                "sync_status": reminders_history[0].status.value if reminders_history else "not_configured",
            },
        }

    async def get_sync_history(
        self,
        service_type: Optional[ServiceType] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """Get sync history."""
        history_list = await self.sync_repo.list_history(
            service_type=service_type,
            limit=limit,
            offset=offset,
        )
        total = await self.sync_repo.count_history(service_type=service_type)

        return {
            "history": [
                {
                    "sync_id": h.id,
                    "service_type": h.service_type.value,
                    "sync_type": h.sync_type.value,
                    "started_at": h.started_at.isoformat(),
                    "completed_at": h.completed_at.isoformat() if h.completed_at else None,
                    "duration_seconds": h.duration_seconds,
                    "status": h.status.value,
                    "result": json.loads(h.result_data) if h.result_data else None,
                    "error_code": h.error_code,
                    "error_message": h.error_message,
                }
                for h in history_list
            ],
            "total": total,
            "limit": limit,
            "offset": offset,
        }
