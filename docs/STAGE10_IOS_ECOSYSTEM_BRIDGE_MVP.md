# Stage 10: iOS Ecosystem Bridge - MVP Design

**Target:** iCloud Calendar and Reminders integration  
**Goal:** Bounded, explicit, inspectable sync between Opti and iOS ecosystem  
**Status:** MVP Design Phase  

---

## 1. Executive Summary

Stage 10 introduces an iOS ecosystem bridge that enables limited bidirectional sync between Opti and Apple's Calendar/Reminders. This MVP focuses on bounded sync with explicit contracts, inspectable status, and clear failure visibility while avoiding premature complexity.

### 1.1 Scope Boundaries

**What's IN:**
- iCloud Calendar bridge: Opti calendar slots ↔ Apple Calendar events
- iCloud Reminders bridge: Reminders list → Opti inbox items
- Explicit sync metadata schema with external_id mapping
- Integration with existing daily orchestration
- Sync failure notifications

**What's OUT:**
- Push notifications to iOS
- Bidirectional sync beyond initial import
- Recurring events / complex calendar rules
- Other calendar providers
- Rich Reminders features (priorities, nested lists)

---

## 2. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           Opti Application                            │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────────────┐     │
│  │   FastAPI    │─────▶│ SyncBridge   │─────▶│ AppleCalendar    │     │
│  │   Endpoints  │      │              │      │   Client         │     │
│  └──────────────┘      └──────┬───────┘      └───────┬──────────┘     │
│                               │                      │                 │
│                               │                      │                 │
│                               ▼                      │                 │
│                    ┌──────────────────┐              │                 │
│                    │ SyncMetadata     │              │                 │
│                    │   Repository     │              │                 │
│                    └──────────────────┘              │                 │
│                               │                      │                 │
│                               ▼                      │                 │
│  ┌─────────────────────────────────────┐             │                 │
│  │         SQLite Database             │             │                 │
│  │  ┌────────────────────────────┐     │             │                 │
│  │  │ calendar_slots             │     │             │                 │
│  │  │ + external_id              │     │             │                 │
│  │  │ + sync_status              │     │             │                 │
│  │  │ + last_sync_at             │     │             │                 │
│  │  │ + sync_error               │     │             │                 │
│  │  └────────────────────────────┘     │             │                 │
│  │  ┌────────────────────────────┐     │             │                 │
│  │  │ sync_metadata              │     │             │                 │
│  │  │ (dedicated table)          │     │             │                 │
│  │  └────────────────────────────┘     │             │                 │
│  └─────────────────────────────────────┘             │                 │
│                                                      │                 │
└──────────────────────────────────────────────────────┼─────────────────┘
                                                       │ HTTPS
                                                       │ Apple Calendar API
                                                       ▼
                                            ┌─────────────────────────┐
                                            │   Apple iCloud Calendar │
                                            │   and Reminders         │
                                            └─────────────────────────┘
```

---

## 3. Component Design

### 3.1 AppleCalendarClient (`opti/sync/apple_calendar_client.py`)

**Responsibilities:**
- Authenticate with Apple Calendar API using app-specific password
- Fetch, create, update, delete calendar events
- Handle Apple Calendar API specifics

**Key Methods:**

```python
class AppleCalendarClient:
    def __init__(self, username: str, password: str, base_url: str = "https://caldav.icloud.com"):
        """Initialize Apple Calendar client with credentials."""
        
    async def connect(self) -> bool:
        """Test connection and authenticate."""
        
    async def fetch_events(
        self, 
        calendar_name: str,
        since: Optional[datetime] = None,
        time_range: Optional[tuple[datetime, datetime]] = None
    ) -> list[AppleCalendarEvent]:
        """Fetch events from remote calendar."""
        
    async def create_event(
        self, 
        calendar_name: str, 
        event: AppleCalendarEvent
    ) -> str:  # Returns event ID
        """Create event on remote calendar."""
        
    async def update_event(
        self, 
        event_id: str, 
        event: AppleCalendarEvent
    ) -> bool:
        """Update event on remote calendar."""
        
    async def delete_event(self, event_id: str) -> bool:
        """Delete event from remote calendar."""
        
    def _build_apple_event(self, slot: CalendarSlot) -> AppleCalendarEvent:
        """Convert CalendarSlot to AppleCalendarEvent format."""
        
    def _parse_apple_event(self, apple_event: AppleCalendarEvent) -> CalendarSlot:
        """Parse AppleCalendarEvent to CalendarSlot."""
```

### 3.2 AppleRemindersClient (`opti/sync/apple_reminders_client.py`)

**Responsibilities:**
- Authenticate with Apple Reminders API
- Fetch, create reminders
- Handle Apple Reminders API specifics

**Key Methods:**

```python
class AppleRemindersClient:
    def __init__(self, username: str, password: str, base_url: str = "https://caldav.icloud.com"):
        """Initialize Apple Reminders client with credentials."""
        
    async def connect(self) -> bool:
        """Test connection and authenticate."""
        
    async def fetch_reminders(
        self, 
        list_name: str,
        completed_since: Optional[datetime] = None
    ) -> list[AppleReminder]:
        """Fetch reminders from remote list."""
        
    async def create_reminder(
        self, 
        list_name: str, 
        reminder: AppleReminder
    ) -> str:  # Returns reminder ID
        """Create reminder on remote list."""
        
    def _build_apple_reminder(self, inbox_item: InboxItem) -> AppleReminder:
        """Convert InboxItem to AppleReminder format."""
        
    def _parse_apple_reminder(self, apple_reminder: AppleReminder) -> InboxItem:
        """Parse AppleReminder to InboxItem."""
```

### 3.3 SyncBridgeService (`opti/sync/sync_bridge_service.py`)

**Responsibilities:**
- Coordinate sync operations between Opti and Apple services
- Handle sync metadata and status tracking
- Integrate with daily orchestration

**Key Methods:**

```python
class SyncBridgeService:
    def __init__(
        self,
        apple_calendar_client: AppleCalendarClient,
        apple_reminders_client: AppleRemindersClient,
        calendar_slot_repository: CalendarSlotRepository,
        inbox_item_repository: InboxItemRepository,
        sync_metadata_repository: SyncMetadataRepository
    ):
        """Initialize sync bridge service with dependencies."""
        
    async def sync_calendar(self, user_id: str) -> SyncResult:
        """
        Synchronize calendar events.
        1. Fetch remote events from Apple Calendar
        2. Match with local slots by external_id
        3. Import new events to Opti (read-only initially)
        4. Push new Opti slots to Apple Calendar
        5. Update sync metadata
        """
        
    async def sync_reminders(self, user_id: str) -> SyncResult:
        """
        Synchronize reminders.
        1. Fetch remote reminders from Apple Reminders
        2. Import new reminders to Opti inbox
        3. Update sync metadata
        """
        
    async def handle_slot_change(
        self, 
        slot_id: str,
        operation: str  # 'create' | 'update' | 'delete'
    ) -> SyncResult:
        """
        Handle individual slot changes and push to Apple Calendar.
        """
        
    async def update_sync_status(
        self,
        entity_type: str,  # 'calendar' | 'reminders'
        entity_id: str,
        status: str,  # 'pending' | 'synced' | 'failed'
        error_msg: Optional[str] = None
    ) -> None:
        """Update sync status for a specific entity."""
```

---

## 4. Sync Strategy

### 4.1 Calendar Sync (Bidirectional - Limited)

**Direction 1: Apple → Opti (Read-Only Import)**
- Fetch events from Apple Calendar
- Match existing slots by external_id
- For unmatched events: create new CalendarSlot with read-only flag
- Update sync metadata

**Direction 2: Opti → Apple (Write)**
- Monitor CalendarSlot changes in Opti
- For new/updated slots without external_id: create in Apple Calendar
- Update sync metadata with external_id

**Algorithm:**

```
1. Fetch all Apple Calendar events in time range
2. For each Apple event:
   a. Find local slot by external_id
   b. If not found: create new read-only slot in Opti
   c. If found: update sync metadata (timestamp, status)
3. Fetch all Opti slots with sync_status != 'synced'
4. For each unsynced slot:
   a. If external_id exists: update Apple event
   b. If external_id doesn't exist: create new Apple event
   c. Update sync metadata with external_id and status
```

### 4.2 Reminders Sync (Unidirectional: Apple → Opti)

**Direction: Apple → Opti**
- Fetch reminders from Apple Reminders
- For new reminders: create InboxItem in Opti
- Track sync status for each reminder

**Algorithm:**

```
1. Fetch all Apple Reminders from specified list
2. For each reminder:
   a. Find existing InboxItem by external_id
   b. If not found: create new InboxItem in Opti
   c. Update sync metadata with status
```

---

## 5. Database Schema

### 5.1 Extend calendar_slots table (Migration)

```sql
-- Add iOS sync fields to calendar_slots
ALTER TABLE calendar_slots ADD COLUMN external_id TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_status TEXT DEFAULT 'not_synced';
ALTER TABLE calendar_slots ADD COLUMN last_sync_at TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_error TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_direction TEXT DEFAULT 'bidirectional';  -- 'bidirectional' | 'readonly'

-- Index for sync queries
CREATE INDEX idx_calendar_slots_external_id ON calendar_slots(external_id) WHERE external_id IS NOT NULL;
CREATE INDEX idx_calendar_slots_sync_status ON calendar_slots(sync_status);
```

### 5.2 New Table: sync_metadata (For comprehensive tracking)

```sql
CREATE TABLE sync_metadata (
    id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL,  -- 'calendar_slot' | 'inbox_item'
    entity_id TEXT NOT NULL,    -- ID of the local entity
    external_id TEXT NOT NULL,  -- ID of the Apple entity
    sync_direction TEXT NOT NULL,  -- 'to_external' | 'from_external' | 'bidirectional'
    sync_status TEXT NOT NULL,  -- 'pending' | 'synced' | 'failed'
    last_sync_at TEXT,
    sync_error TEXT,
    sync_context TEXT,          -- JSON for additional sync metadata
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (entity_id) REFERENCES calendar_slots(id) ON DELETE CASCADE
);

CREATE INDEX idx_sync_metadata_entity ON sync_metadata(entity_type, entity_id);
CREATE INDEX idx_sync_metadata_external ON sync_metadata(external_id);
CREATE INDEX idx_sync_metadata_status ON sync_metadata(sync_status);
CREATE INDEX idx_sync_metadata_type_status ON sync_metadata(entity_type, sync_status);
```

### 5.3 New Table: sync_config

```sql
CREATE TABLE sync_config (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    service_type TEXT NOT NULL,  -- 'apple_calendar' | 'apple_reminders'
    config_data TEXT NOT NULL,   -- JSON with credentials, calendar names, etc.
    enabled INTEGER NOT NULL DEFAULT 1,  -- Boolean: 0 or 1
    last_sync_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE UNIQUE INDEX idx_sync_config_user_service ON sync_config(user_id, service_type);
```

---

## 6. Integration with Daily Orchestration

### 6.1 New Orchestration Steps

Add to daily pipeline definition:

```python
DAILY_PIPELINE_STEPS = [
    # ... existing steps ...
    {
        "name": "ios_calendar_sync",
        "phase": "sync",
        "function": "opti.sync.steps.calendar_sync.run_ios_calendar_sync",
        "depends_on": ["inbox_batch"],  # Run after inbox processing
        "idempotency_key": "daily:ios_calendar_sync:{date}"
    },
    {
        "name": "ios_reminders_sync", 
        "phase": "sync",
        "function": "opti.sync.steps.reminders_sync.run_ios_reminders_sync",
        "depends_on": ["ios_calendar_sync"],  # Run after calendar sync
        "idempotency_key": "daily:ios_reminders_sync:{date}"
    },
    # ... remaining steps ...
]
```

### 6.2 New Step Implementations

**Calendar Sync Step (`opti/sync/steps/calendar_sync.py`):**

```python
async def run_ios_calendar_sync(context: OrchestrationContext) -> Dict:
    """Execute iOS calendar sync as part of daily orchestration."""
    
    sync_service = SyncBridgeService.from_context(context)
    user_id = context.get("user_id")
    
    try:
        result = await sync_service.sync_calendar(user_id)
        
        # Mirror sync errors to unified error storage
        if result.errors:
            for error in result.errors:
                await context.error_reporter.report_error(
                    level="WARNING",
                    source="orchestration",
                    error_type="sync_error",
                    message=f"iOS calendar sync error: {error}",
                    context={"step": "ios_calendar_sync", "user_id": user_id},
                    correlation_id=context.run_id
                )
        
        return {
            "sync_result": result.dict(),
            "stats": {
                "events_fetched": len(result.events_fetched),
                "events_imported": len(result.events_imported),
                "events_pushed": len(result.events_pushed),
                "errors": len(result.errors)
            }
        }
    except Exception as e:
        # Log to unified error storage
        await context.error_reporter.report_error(
            level="ERROR",
            source="orchestration",
            error_type="sync_failure",
            message=str(e),
            context={"step": "ios_calendar_sync", "user_id": user_id},
            correlation_id=context.run_id,
            stack_trace=traceback.format_exc()
        )
        raise
```

**Reminders Sync Step (`opti/sync/steps/reminders_sync.py`):**

```python
async def run_ios_reminders_sync(context: OrchestrationContext) -> Dict:
    """Execute iOS reminders sync as part of daily orchestration."""
    
    sync_service = SyncBridgeService.from_context(context)
    user_id = context.get("user_id")
    
    try:
        result = await sync_service.sync_reminders(user_id)
        
        # Mirror sync errors to unified error storage
        if result.errors:
            for error in result.errors:
                await context.error_reporter.report_error(
                    level="WARNING", 
                    source="orchestration",
                    error_type="sync_error",
                    message=f"iOS reminders sync error: {error}",
                    context={"step": "ios_reminders_sync", "user_id": user_id},
                    correlation_id=context.run_id
                )
        
        return {
            "sync_result": result.dict(),
            "stats": {
                "reminders_fetched": len(result.reminders_fetched),
                "reminders_imported": len(result.reminders_imported),
                "errors": len(result.errors)
            }
        }
    except Exception as e:
        # Log to unified error storage
        await context.error_reporter.report_error(
            level="ERROR",
            source="orchestration", 
            error_type="sync_failure",
            message=str(e),
            context={"step": "ios_reminders_sync", "user_id": user_id},
            correlation_id=context.run_id,
            stack_trace=traceback.format_exc()
        )
        raise
```

---

## 7. Error Handling

### 7.1 Network Failures

**Strategy:** Retry with exponential backoff

```python
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    retry=(lambda x: isinstance(x, AppleCalendarNetworkError))
)
async def fetch_events_with_retry(client, calendar_name):
    return await client.fetch_events(calendar_name)
```

### 7.2 Authentication Errors

**Strategy:** Immediate notification, disable sync

```python
try:
    await apple_client.connect()
except AppleCalendarAuthError:
    # Disable sync for this service
    await sync_config_repo.update(user_id, service_type, enabled=False)
    # Log to unified error storage
    await context.error_reporter.report_error(
        level="ERROR",
        source="sync",
        error_type="auth_failure",
        message="Apple Calendar sync disabled due to authentication failure",
        context={"service": "apple_calendar", "user_id": user_id},
        correlation_id=context.correlation_id
    )
```

### 7.3 Sync Errors

**Strategy:** Update sync_status to 'failed', log to unified error storage

```python
if sync_error:
    await sync_metadata_repo.update(
        entity_type="calendar_slot",
        entity_id=slot_id,
        sync_status="failed",
        sync_error=str(sync_error),
        last_sync_at=datetime.now().isoformat()
    )
    
    # Mirror to unified error storage
    await context.error_reporter.report_error(
        level="WARNING",
        source="sync",
        error_type="sync_error",
        message=f"Sync failed for slot {slot_id}: {sync_error}",
        context={"entity_type": "calendar_slot", "entity_id": slot_id},
        correlation_id=context.correlation_id
    )
```

---

## 8. Security

### 8.1 Credential Storage

Follow the same encryption pattern as CalDAV integration:

```python
from cryptography.fernet import Fernet

class AppleCredentialStore:
    def __init__(self, encryption_key: bytes):
        self.cipher = Fernet(encryption_key)
        
    def store_credentials(
        self,
        user_id: str,
        username: str,
        password: str,
        service_type: str
    ) -> None:
        encrypted_password = self.cipher.encrypt(password.encode())
        config_data = {
            "username": username,
            "password": encrypted_password.decode('utf-8'),
            "calendar_name": "Opti",
            "reminders_list": "Inbox"
        }
        # Store in sync_config table
        await sync_config_repo.upsert(user_id, service_type, config_data, enabled=True)
        
    def get_credentials(self, user_id: str, service_type: str) -> dict:
        config = await sync_config_repo.get(user_id, service_type)
        encrypted_password = config['config_data']['password'].encode()
        decrypted_password = self.cipher.decrypt(encrypted_password).decode()
        return {
            **config['config_data'],
            "password": decrypted_password
        }
```

### 8.2 Apple App-Specific Password Setup

Same as CalDAV: users generate app-specific passwords for Opti.

---

## 9. Implementation Order

### Phase 1: Infrastructure Setup (Week 1)

**Deliverables:**
- Database migrations for sync_metadata and sync_config tables
- `opti/sync/models.py` with SyncResult and Apple entity models
- `opti/sync/repositories/sync_metadata_repository.py`
- `opti/sync/repositories/sync_config_repository.py`

**Success Criteria:**
- Tables created successfully
- Repository methods working for CRUD operations
- Models properly defined

### Phase 2: Apple Clients (Week 2)

**Deliverables:**
- `opti/sync/apple_calendar_client.py`
- `opti/sync/apple_reminders_client.py`
- Unit tests with mock Apple API responses

**Success Criteria:**
- Can authenticate with Apple Calendar API
- Can fetch/create/update/delete events
- Can fetch/create reminders

### Phase 3: Sync Bridge Service (Week 3)

**Deliverables:**
- `opti/sync/sync_bridge_service.py`
- Core sync logic for calendar and reminders
- Integration tests

**Success Criteria:**
- Calendar sync works (Apple → Opti import)
- Calendar sync works (Opti → Apple push)
- Reminders sync works (Apple → Opti import)
- Sync metadata properly tracked

### Phase 4: Orchestration Integration (Week 4)

**Deliverables:**
- Daily pipeline step definitions
- Step implementation files
- Error handling integration with unified error storage
- API endpoints for manual sync

**Success Criteria:**
- Calendar sync runs as part of daily orchestration
- Reminders sync runs as part of daily orchestration
- Errors properly logged to unified error storage
- Manual sync endpoints work

### Phase 5: UI Integration (Week 5)

**Deliverables:**
- Settings UI for Apple sync configuration
- Sync status visibility in relevant screens
- Error reporting in UI

**Success Criteria:**
- Users can configure Apple credentials
- Sync status is visible for calendar slots
- Sync errors are displayed appropriately

---

## 10. API Contracts

### 10.1 Configuration Endpoints

```http
POST /api/v1/sync/apple/config
Content-Type: application/json

{
  "service_type": "apple_calendar",
  "credentials": {
    "username": "user@appleid.com",
    "password": "app-specific-password",
    "calendar_name": "Opti"
  },
  "enabled": true
}

Response: 200 OK
{
  "success": true,
  "message": "Apple calendar sync configured successfully"
}
```

```http
GET /api/v1/sync/apple/config
Response: 200 OK
{
  "calendar": {
    "enabled": true,
    "configured": true,
    "calendar_name": "Opti",
    "last_sync_at": "2026-03-26T10:00:00Z"
  },
  "reminders": {
    "enabled": true,
    "configured": true,
    "reminders_list": "Inbox",
    "last_sync_at": "2026-03-26T10:00:00Z"
  }
}
```

### 10.2 Manual Sync Endpoints

```http
POST /api/v1/sync/apple/calendar/sync
Response: 200 OK
{
  "success": true,
  "result": {
    "events_fetched": 5,
    "events_imported": 2,
    "events_pushed": 1,
    "errors": []
  }
}
```

```http
POST /api/v1/sync/apple/reminders/sync
Response: 200 OK
{
  "success": true,
  "result": {
    "reminders_fetched": 3,
    "reminders_imported": 2,
    "errors": []
  }
}
```

### 10.3 Status Endpoints

```http
GET /api/v1/sync/apple/status
Response: 200 OK
{
  "calendar": {
    "enabled": true,
    "last_sync_at": "2026-03-26T10:00:00Z",
    "sync_status": "success",
    "error_count": 0
  },
  "reminders": {
    "enabled": true,
    "last_sync_at": "2026-03-26T10:00:00Z",
    "sync_status": "success",
    "error_count": 0
  }
}
```

---

## 11. Testing Strategy

### Unit Tests
- Apple clients: mock HTTP responses
- SyncBridgeService: mock Apple clients and repositories
- Model validation: test data structures

### Integration Tests
- Connect to real Apple services (test account)
- Full sync cycle: create → sync → verify
- Error scenarios with network/auth failures

### Manual Testing Checklist
- [ ] Configure Apple Calendar sync
- [ ] Configure Apple Reminders sync
- [ ] Create event in Apple Calendar → appears in Opti
- [ ] Create slot in Opti → appears in Apple Calendar
- [ ] Create reminder in Apple → appears in Opti inbox
- [ ] Sync errors properly logged and visible
- [ ] Daily orchestration includes sync steps
- [ ] Credentials stored securely

---

## 12. Success Metrics

### 12.1 Functional Metrics
- Calendar sync success rate > 95%
- Reminders sync success rate > 95%
- Average sync time < 30 seconds
- Zero credential leaks in logs

### 12.2 Operational Metrics
- Sync errors properly categorized and visible
- Daily orchestration continues despite sync failures
- Manual retry functionality works
- Sync metadata accurately reflects status

### 12.3 User Experience Metrics
- Simple setup process for Apple sync
- Clear feedback on sync status
- Understandable error messages
- No performance degradation to core Opti functions

---

## 13. Known Limitations (MVP)

1. **Unidirectional Reminders**: Only Apple → Opti, not Opti → Apple
2. **Limited Calendar Features**: No recurring events, complex rules
3. **Read-Only Imported Events**: Apple events imported as read-only in Opti
4. **Single Calendar/List**: One calendar and one reminders list per user

---

## 14. Future Enhancements

1. **Rich Reminders Sync**: Support for priorities, due dates, nested lists
2. **Bidirectional Reminders**: Opti tasks → Apple Reminders
3. **Multiple Calendars**: Sync with multiple Apple calendars
4. **Real-time Sync**: Webhook-based or frequent polling for immediate sync
5. **Other iOS Features**: Notes, Contacts integration

---

**End of MVP Design Document**