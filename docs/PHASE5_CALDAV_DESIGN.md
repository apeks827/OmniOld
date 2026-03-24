# Phase 5: CalDAV Integration - Technical Design

**Target:** iCloud CalDAV (https://caldav.icloud.com)  
**Goal:** Bidirectional sync between Opti calendar_slots and Apple Calendar  
**Status:** Design Phase

---

## 1. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         Opti Application                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────┐      ┌──────────────┐      ┌───────────────┐ │
│  │   FastAPI    │─────▶│ SyncService  │─────▶│ CalDAVClient  │ │
│  │   Endpoints  │      │              │      │               │ │
│  └──────────────┘      └──────┬───────┘      └───────┬───────┘ │
│                               │                      │          │
│                               │                      │          │
│                               ▼                      │          │
│                    ┌──────────────────┐             │          │
│                    │ ConflictResolver │             │          │
│                    └──────────────────┘             │          │
│                               │                      │          │
│                               ▼                      │          │
│  ┌─────────────────────────────────────┐            │          │
│  │         SQLite Database             │            │          │
│  │  ┌────────────────────────────┐     │            │          │
│  │  │ calendar_slots             │     │            │          │
│  │  │ + remote_id                │     │            │          │
│  │  │ + remote_etag              │     │            │          │
│  │  │ + sync_status              │     │            │          │
│  │  │ + last_synced_at           │     │            │          │
│  │  └────────────────────────────┘     │            │          │
│  │  ┌────────────────────────────┐     │            │          │
│  │  │ calendar_sync_state        │     │            │          │
│  │  └────────────────────────────┘     │            │          │
│  │  ┌────────────────────────────┐     │            │          │
│  │  │ sync_conflicts             │     │            │          │
│  │  └────────────────────────────┘     │            │          │
│  └─────────────────────────────────────┘            │          │
│                                                      │          │
└──────────────────────────────────────────────────────┼──────────┘
                                                       │
                                                       │ HTTPS
                                                       │ CalDAV Protocol
                                                       ▼
                                            ┌──────────────────┐
                                            │  iCloud CalDAV   │
                                            │  caldav.icloud   │
                                            │      .com        │
                                            └──────────────────┘
```

**Data Flow:**

1. **Pull Sync (Remote → Local):**
   - SyncService triggers every 15 minutes
   - CalDAVClient fetches changes from iCloud (using sync-token)
   - ConflictResolver detects conflicts (compare etags + timestamps)
   - Updates applied to calendar_slots table
   - Conflicts stored in sync_conflicts table

2. **Push Sync (Local → Remote):**
   - User creates/updates/deletes slot via API
   - SyncService immediately pushes to iCloud
   - CalDAVClient sends VEVENT to iCloud
   - Updates remote_id and remote_etag in calendar_slots
   - On conflict, stores in sync_conflicts table

---

## 2. Component Design

### 2.1 CalDAVClient (`opti/sync/caldav_client.py`)

**Responsibilities:**
- Establish CalDAV connection to iCloud
- Authenticate using app-specific password
- Fetch remote calendar events
- Create/update/delete events on remote calendar
- Handle CalDAV protocol specifics (PROPFIND, REPORT, PUT, DELETE)

**Key Methods:**

```python
class CalDAVClient:
    def __init__(self, url: str, username: str, password: str):
        """Initialize CalDAV client with credentials."""
        
    async def connect(self) -> bool:
        """Test connection and authenticate."""
        
    async def fetch_events(
        self, 
        calendar_url: str,
        sync_token: Optional[str] = None,
        time_range: Optional[tuple[datetime, datetime]] = None
    ) -> tuple[list[CalDAVEvent], str]:
        """
        Fetch events from remote calendar.
        Returns: (events, new_sync_token)
        """
        
    async def create_event(
        self, 
        calendar_url: str, 
        event: CalDAVEvent
    ) -> tuple[str, str]:
        """
        Create event on remote calendar.
        Returns: (remote_id, etag)
        """
        
    async def update_event(
        self, 
        event_url: str, 
        event: CalDAVEvent,
        if_match_etag: str
    ) -> str:
        """
        Update event on remote calendar.
        Returns: new_etag
        """
        
    async def delete_event(
        self, 
        event_url: str,
        if_match_etag: str
    ) -> bool:
        """Delete event from remote calendar."""
        
    def _build_vevent(self, event: CalDAVEvent) -> str:
        """Convert CalDAVEvent to iCalendar VEVENT format."""
        
    def _parse_vevent(self, ical_data: str) -> CalDAVEvent:
        """Parse iCalendar VEVENT to CalDAVEvent."""
```

**Dependencies:**
- `caldav` library (Python CalDAV client)
- `icalendar` library (iCalendar format parsing)
- `httpx` (async HTTP client)

**Error Handling:**
- Network errors: raise `CalDAVNetworkError`
- Auth errors: raise `CalDAVAuthError`
- Conflict errors (412 Precondition Failed): raise `CalDAVConflictError`

---

### 2.2 SyncService (`opti/sync/sync_service.py`)

**Responsibilities:**
- Orchestrate sync operations
- Coordinate between CalDAVClient and local database
- Trigger pull/push sync
- Detect and handle conflicts
- Maintain sync state

**Key Methods:**

```python
class SyncService:
    def __init__(
        self,
        caldav_client: CalDAVClient,
        slot_repository: CalendarSlotRepository,
        sync_state_repository: SyncStateRepository,
        conflict_repository: ConflictRepository,
        conflict_resolver: ConflictResolver
    ):
        """Initialize sync service with dependencies."""
        
    async def pull_changes(self, user_id: str) -> SyncResult:
        """
        Pull changes from remote calendar.
        1. Get last sync_token from sync_state
        2. Fetch remote events since last sync
        3. For each remote event:
           - Find matching local slot by remote_id
           - Detect conflicts (compare etags + timestamps)
           - Apply changes or store conflict
        4. Update sync_token in sync_state
        """
        
    async def push_changes(
        self, 
        user_id: str, 
        slot_id: str,
        operation: str  # 'create' | 'update' | 'delete'
    ) -> SyncResult:
        """
        Push local change to remote calendar.
        1. Get local slot from database
        2. Convert to CalDAVEvent
        3. Send to remote (create/update/delete)
        4. Update remote_id, remote_etag, sync_status
        5. On conflict, store in sync_conflicts
        """
        
    async def detect_conflicts(
        self,
        local_slot: CalendarSlot,
        remote_event: CalDAVEvent
    ) -> Optional[Conflict]:
        """
        Detect sync conflicts.
        Conflict occurs when:
        - Both local and remote modified since last sync
        - ETags don't match
        - Timestamps indicate concurrent modification
        """
        
    async def resolve_conflict(
        self,
        conflict_id: str,
        resolution: str  # 'use_local' | 'use_remote' | 'merge'
    ) -> None:
        """Apply conflict resolution strategy."""
```

**Sync Result Model:**

```python
class SyncResult(BaseModel):
    success: bool
    events_pulled: int
    events_pushed: int
    conflicts_detected: int
    errors: list[str]
```

---

### 2.3 ConflictResolver (`opti/sync/conflict_resolver.py`)

**Responsibilities:**
- Implement conflict resolution strategies
- Provide conflict resolution UI data
- Apply user-selected resolution

**Conflict Types:**

1. **Concurrent Modification:**
   - Local and remote both modified since last sync
   - Strategy: Store conflict, ask user

2. **Delete-Update Conflict:**
   - Local deleted, remote updated (or vice versa)
   - Strategy: Store conflict, ask user

3. **ETag Mismatch:**
   - Remote ETag changed unexpectedly
   - Strategy: Retry with fresh ETag

**Resolution Strategies:**

```python
class ConflictResolver:
    async def resolve_use_local(
        self,
        conflict: Conflict,
        slot: CalendarSlot
    ) -> None:
        """
        Use local version.
        1. Force push to remote (overwrite)
        2. Update remote_etag
        3. Mark conflict as resolved
        """
        
    async def resolve_use_remote(
        self,
        conflict: Conflict,
        remote_event: CalDAVEvent
    ) -> None:
        """
        Use remote version.
        1. Overwrite local slot
        2. Update remote_id, remote_etag
        3. Mark conflict as resolved
        """
        
    async def resolve_merge(
        self,
        conflict: Conflict,
        merge_strategy: dict
    ) -> None:
        """
        Merge local and remote.
        User provides merge strategy:
        - title: 'local' | 'remote'
        - start_time: 'local' | 'remote'
        - end_time: 'local' | 'remote'
        etc.
        """
```

---

## 3. Sync Strategy

### 3.1 Pull Sync (Remote → Local)

**Trigger:** Background job every 15 minutes

**Algorithm:**

```
1. Get sync_state for user
2. Fetch remote events since last sync_token
3. For each remote event:
   a. Find local slot by remote_id
   b. If not found:
      - Create new local slot
      - Set remote_id, remote_etag, sync_status='synced'
   c. If found:
      - Compare remote_etag with stored etag
      - If match: skip (no changes)
      - If mismatch:
        * Check local updated_at vs last_synced_at
        * If local not modified: apply remote changes
        * If local modified: CONFLICT → store in sync_conflicts
4. Update sync_token in sync_state
5. Return SyncResult
```

**Optimization:**
- Use CalDAV sync-token for incremental sync
- Only fetch events in time range (e.g., -30 days to +90 days)
- Batch database updates

---

### 3.2 Push Sync (Local → Remote)

**Trigger:** Immediate on user action (create/update/delete slot)

**Algorithm:**

```
1. User creates/updates/deletes slot via API
2. SyncService.push_changes() called
3. For CREATE:
   a. Convert slot to CalDAVEvent
   b. CalDAVClient.create_event()
   c. Store remote_id, remote_etag in slot
   d. Set sync_status='synced', last_synced_at=now
4. For UPDATE:
   a. Get current remote_etag from slot
   b. Convert slot to CalDAVEvent
   c. CalDAVClient.update_event(if_match_etag=remote_etag)
   d. Update remote_etag in slot
   e. Set sync_status='synced', last_synced_at=now
   f. On 412 Precondition Failed:
      - Fetch fresh remote event
      - Detect conflict
      - Store in sync_conflicts
      - Set sync_status='conflict'
5. For DELETE:
   a. Get remote_id, remote_etag from slot
   b. CalDAVClient.delete_event(if_match_etag=remote_etag)
   c. Delete local slot
   d. On 412 Precondition Failed:
      - Fetch fresh remote event
      - Store delete-update conflict
```

**Error Handling:**
- Network failure: Set sync_status='pending', retry later
- Auth failure: Notify user, pause sync
- Conflict: Store in sync_conflicts, notify user

---

### 3.3 Conflict Detection

**Conflict occurs when:**

```python
def is_conflict(local_slot: CalendarSlot, remote_event: CalDAVEvent) -> bool:
    # Remote ETag changed
    if local_slot.remote_etag != remote_event.etag:
        # Local also modified since last sync
        if local_slot.updated_at > local_slot.last_synced_at:
            return True
    return False
```

**Conflict Data:**

```python
class Conflict(BaseModel):
    id: str
    user_id: str
    slot_id: str
    conflict_type: str  # 'concurrent_modification' | 'delete_update'
    local_snapshot: dict  # Local slot data
    remote_snapshot: dict  # Remote event data
    detected_at: datetime
    resolved_at: Optional[datetime]
    resolution: Optional[str]  # 'use_local' | 'use_remote' | 'merge'
```

---

## 4. Database Schema

### 4.1 Migration: Add Sync Fields to calendar_slots

```sql
-- Add CalDAV sync fields to calendar_slots
ALTER TABLE calendar_slots ADD COLUMN remote_id TEXT;
ALTER TABLE calendar_slots ADD COLUMN remote_etag TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_status TEXT DEFAULT 'not_synced';
ALTER TABLE calendar_slots ADD COLUMN last_synced_at TEXT;

-- Sync status: 'not_synced' | 'synced' | 'pending' | 'conflict' | 'error'
-- Check constraint
CREATE TRIGGER check_sync_status_calendar_slots
BEFORE INSERT ON calendar_slots
FOR EACH ROW
WHEN NEW.sync_status NOT IN ('not_synced', 'synced', 'pending', 'conflict', 'error')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_status');
END;

-- Index for sync queries
CREATE INDEX idx_calendar_slots_sync_status ON calendar_slots(user_id, sync_status);
CREATE INDEX idx_calendar_slots_remote_id ON calendar_slots(remote_id) WHERE remote_id IS NOT NULL;
```

### 4.2 New Table: calendar_sync_state

```sql
CREATE TABLE calendar_sync_state (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    calendar_url TEXT NOT NULL,
    sync_token TEXT,
    last_pull_at TEXT,
    last_push_at TEXT,
    sync_enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX idx_sync_state_user ON calendar_sync_state(user_id);
```

**Fields:**
- `sync_token`: CalDAV sync-token for incremental sync
- `last_pull_at`: Last successful pull sync timestamp
- `last_push_at`: Last successful push sync timestamp
- `sync_enabled`: User can pause sync

### 4.3 New Table: sync_conflicts

```sql
CREATE TABLE sync_conflicts (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    slot_id TEXT NOT NULL,
    conflict_type TEXT NOT NULL,
    local_snapshot TEXT NOT NULL,  -- JSON
    remote_snapshot TEXT NOT NULL,  -- JSON
    detected_at TEXT NOT NULL,
    resolved_at TEXT,
    resolution TEXT,  -- 'use_local' | 'use_remote' | 'merge'
    resolution_metadata TEXT,  -- JSON (merge strategy details)
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (slot_id) REFERENCES calendar_slots(id),
    CHECK (conflict_type IN ('concurrent_modification', 'delete_update', 'etag_mismatch')),
    CHECK (resolution IS NULL OR resolution IN ('use_local', 'use_remote', 'merge'))
);

CREATE INDEX idx_sync_conflicts_user ON sync_conflicts(user_id, detected_at);
CREATE INDEX idx_sync_conflicts_unresolved ON sync_conflicts(user_id) WHERE resolved_at IS NULL;
```

---

## 5. Error Handling

### 5.1 Network Failures

**Strategy:** Retry with exponential backoff

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    retry=retry_if_exception_type(CalDAVNetworkError)
)
async def fetch_events_with_retry(...):
    return await caldav_client.fetch_events(...)
```

**On persistent failure:**
- Set sync_status='error'
- Log error in action_decisions table
- Notify user (optional)

### 5.2 Authentication Errors

**Strategy:** Immediate notification, pause sync

```python
try:
    await caldav_client.connect()
except CalDAVAuthError:
    # Disable sync
    await sync_state_repo.update(user_id, sync_enabled=False)
    # Notify user
    await notification_service.send(
        user_id,
        "CalDAV sync disabled: authentication failed. Please check credentials."
    )
```

### 5.3 Conflicts

**Strategy:** Store conflict, notify user, provide resolution UI

```python
if conflict := await sync_service.detect_conflicts(local_slot, remote_event):
    # Store conflict
    await conflict_repo.create(conflict)
    # Set slot status
    await slot_repo.update(slot_id, sync_status='conflict')
    # Notify user
    await notification_service.send(
        user_id,
        f"Sync conflict detected for '{local_slot.title}'. Please resolve."
    )
```

---

## 6. Security

### 6.1 Credential Storage

**Requirements:**
- CalDAV credentials must be encrypted at rest
- Use app-specific password for iCloud (not main password)

**Implementation:**

```python
from cryptography.fernet import Fernet

class CredentialStore:
    def __init__(self, encryption_key: bytes):
        self.cipher = Fernet(encryption_key)
        
    def store_credentials(
        self,
        user_id: str,
        username: str,
        password: str
    ) -> None:
        encrypted_password = self.cipher.encrypt(password.encode())
        # Store in database or secure keyring
        
    def get_credentials(self, user_id: str) -> tuple[str, str]:
        encrypted_password = # fetch from database
        password = self.cipher.decrypt(encrypted_password).decode()
        return username, password
```

**Encryption Key Management:**
- Store encryption key in environment variable or secure vault
- Never commit encryption key to git
- Rotate keys periodically

### 6.2 iCloud App-Specific Password

**Setup Instructions for Users:**

1. Go to https://appleid.apple.com
2. Sign in with Apple ID
3. Navigate to "Security" → "App-Specific Passwords"
4. Generate new password for "Opti Calendar Sync"
5. Copy password (format: xxxx-xxxx-xxxx-xxxx)
6. Enter in Opti settings

**Configuration:**

```toml
[caldav]
url = "https://caldav.icloud.com"
username = "your-apple-id@icloud.com"
password = "xxxx-xxxx-xxxx-xxxx"  # App-specific password
calendar_name = "Opti"
```

---

## 7. Implementation Order

### Step 1: CalDAV Client + Basic Connect (Week 1)

**Deliverables:**
- `opti/sync/caldav_client.py`
- `opti/sync/models.py` (CalDAVEvent, SyncResult)
- Unit tests for CalDAVClient
- Integration test: connect to iCloud CalDAV

**Tasks:**
1. Install dependencies: `caldav`, `icalendar`
2. Implement CalDAVClient.connect()
3. Implement CalDAVClient._build_vevent()
4. Implement CalDAVClient._parse_vevent()
5. Write tests with mock CalDAV server

**Success Criteria:**
- Can authenticate with iCloud CalDAV
- Can parse iCalendar VEVENT format
- Can build iCalendar VEVENT format

---

### Step 2: Pull Sync (Read-Only) (Week 2)

**Deliverables:**
- Database migration: add sync fields to calendar_slots
- Database migration: create calendar_sync_state table
- `opti/sync/sync_service.py` (pull_changes only)
- `opti/sync/repositories/sync_state_repository.py`
- API endpoint: `POST /api/v1/sync/pull`
- Background job: scheduled pull every 15 min

**Tasks:**
1. Create database migrations
2. Implement CalDAVClient.fetch_events()
3. Implement SyncService.pull_changes()
4. Implement SyncStateRepository
5. Create API endpoint for manual pull
6. Set up background job (APScheduler or similar)
7. Write integration tests

**Success Criteria:**
- Can fetch events from iCloud
- Events stored in calendar_slots with remote_id
- Sync token persisted for incremental sync
- Background job runs every 15 minutes

---

### Step 3: Push Sync (Write) (Week 3)

**Deliverables:**
- Implement CalDAVClient.create_event()
- Implement CalDAVClient.update_event()
- Implement CalDAVClient.delete_event()
- Implement SyncService.push_changes()
- Hook push_changes into calendar slot API endpoints
- API endpoint: `POST /api/v1/sync/push/{slot_id}`

**Tasks:**
1. Implement CalDAV write operations
2. Implement SyncService.push_changes()
3. Integrate push sync into slot create/update/delete endpoints
4. Handle network errors with retry
5. Write integration tests

**Success Criteria:**
- Creating slot in Opti creates event in iCloud
- Updating slot in Opti updates event in iCloud
- Deleting slot in Opti deletes event in iCloud
- Network failures handled gracefully

---

### Step 4: Conflict Detection + Resolution UI (Week 4)

**Deliverables:**
- Database migration: create sync_conflicts table
- `opti/sync/conflict_resolver.py`
- `opti/sync/repositories/conflict_repository.py`
- API endpoints:
  - `GET /api/v1/sync/conflicts` - List conflicts
  - `GET /api/v1/sync/conflicts/{id}` - Get conflict details
  - `POST /api/v1/sync/conflicts/{id}/resolve` - Resolve conflict
- Conflict detection in pull/push sync

**Tasks:**
1. Create sync_conflicts table migration
2. Implement ConflictResolver
3. Implement ConflictRepository
4. Add conflict detection to SyncService
5. Create conflict resolution API endpoints
6. Write tests for all conflict scenarios

**Success Criteria:**
- Concurrent modifications detected as conflicts
- Conflicts stored in sync_conflicts table
- User can view conflict details (local vs remote)
- User can resolve conflicts (use_local, use_remote, merge)
- Resolved conflicts applied correctly

---

## 8. Testing Strategy

### Unit Tests
- CalDAVClient: mock HTTP responses
- SyncService: mock CalDAVClient and repositories
- ConflictResolver: test all resolution strategies

### Integration Tests
- Connect to real iCloud CalDAV (test account)
- Full sync cycle: create → pull → update → push
- Conflict scenarios with concurrent modifications

### Manual Testing Checklist
- [ ] Create event in Opti → appears in Apple Calendar
- [ ] Create event in Apple Calendar → appears in Opti
- [ ] Update event in Opti → updates in Apple Calendar
- [ ] Update event in Apple Calendar → updates in Opti
- [ ] Delete event in Opti → deletes in Apple Calendar
- [ ] Delete event in Apple Calendar → deletes in Opti
- [ ] Concurrent modification → conflict detected
- [ ] Resolve conflict with "use local" → local wins
- [ ] Resolve conflict with "use remote" → remote wins
- [ ] Network failure → retry with backoff
- [ ] Auth failure → sync paused, user notified

---

## 9. Future Enhancements

1. **Multiple Calendar Support**
   - Sync with multiple iCloud calendars
   - Map Opti slot_type to different calendars

2. **Selective Sync**
   - User chooses which slots to sync
   - Filter by slot_type or priority

3. **Conflict Auto-Resolution**
   - Learn from user's resolution patterns
   - Auto-resolve low-confidence conflicts

4. **Real-Time Sync**
   - WebSocket or webhook for instant sync
   - Reduce pull interval to 1-5 minutes

5. **Other CalDAV Providers**
   - Google Calendar
   - Nextcloud
   - Generic CalDAV servers

---

**End of Design Document**
