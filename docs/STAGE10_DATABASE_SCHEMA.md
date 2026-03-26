# Stage 10: iOS Ecosystem Bridge - Database Schema

**Version:** 1.0  
**Last Updated:** 2026-03-27  
**Status:** Design Phase

This document defines the exact database schema changes needed for Stage 10 iOS Calendar/Reminders integration.

---

## 1. Overview

Stage 10 introduces sync metadata tracking for iOS ecosystem integration. The schema design follows these principles:

1. **Explicit external_id mapping** - Clear linkage between Opti entities and Apple entities
2. **Inspectable sync status** - Every entity has visible sync state
3. **Error visibility** - Sync failures are captured and queryable
4. **Minimal schema impact** - Extend existing tables where possible, add new tables only when necessary

---

## 2. Schema Changes

### 2.1 Extend calendar_slots Table

Add sync-related columns to the existing `calendar_slots` table:

```sql
-- Migration: 010_add_ios_sync_to_calendar_slots.sql

-- Add iOS sync fields to calendar_slots
ALTER TABLE calendar_slots ADD COLUMN external_id TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_status TEXT DEFAULT 'not_synced';
ALTER TABLE calendar_slots ADD COLUMN last_sync_at TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_error TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_direction TEXT DEFAULT 'bidirectional';

-- Sync status constraint
-- Valid values: 'not_synced' | 'pending' | 'synced' | 'failed'
CREATE TRIGGER check_sync_status_calendar_slots
BEFORE INSERT ON calendar_slots
FOR EACH ROW
WHEN NEW.sync_status NOT IN ('not_synced', 'pending', 'synced', 'failed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_status value');
END;

CREATE TRIGGER check_sync_status_calendar_slots_update
BEFORE UPDATE ON calendar_slots
FOR EACH ROW
WHEN NEW.sync_status NOT IN ('not_synced', 'pending', 'synced', 'failed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_status value');
END;

-- Sync direction constraint
-- Valid values: 'bidirectional' | 'readonly' | 'writeonly'
CREATE TRIGGER check_sync_direction_calendar_slots
BEFORE INSERT ON calendar_slots
FOR EACH ROW
WHEN NEW.sync_direction NOT IN ('bidirectional', 'readonly', 'writeonly')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_direction value');
END;

CREATE TRIGGER check_sync_direction_calendar_slots_update
BEFORE UPDATE ON calendar_slots
FOR EACH ROW
WHEN NEW.sync_direction NOT IN ('bidirectional', 'readonly', 'writeonly')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_direction value');
END;

-- Indexes for sync queries
CREATE INDEX idx_calendar_slots_external_id 
ON calendar_slots(external_id) 
WHERE external_id IS NOT NULL;

CREATE INDEX idx_calendar_slots_sync_status 
ON calendar_slots(sync_status);

CREATE INDEX idx_calendar_slots_sync_pending 
ON calendar_slots(sync_status, last_sync_at) 
WHERE sync_status IN ('pending', 'failed');
```

**Column Descriptions:**

| Column | Type | Description |
|--------|------|-------------|
| `external_id` | TEXT | Apple Calendar event ID (e.g., `apple_evt_123`) |
| `sync_status` | TEXT | Current sync status: `not_synced`, `pending`, `synced`, `failed` |
| `last_sync_at` | TEXT | ISO 8601 timestamp of last sync attempt |
| `sync_error` | TEXT | Error message if sync failed |
| `sync_direction` | TEXT | Sync direction: `bidirectional`, `readonly`, `writeonly` |

---

### 2.2 Extend inbox_items Table

Add sync-related columns to the existing `inbox_items` table:

```sql
-- Migration: 011_add_ios_sync_to_inbox_items.sql

-- Add iOS sync fields to inbox_items
ALTER TABLE inbox_items ADD COLUMN external_id TEXT;
ALTER TABLE inbox_items ADD COLUMN sync_status TEXT DEFAULT 'not_synced';
ALTER TABLE inbox_items ADD COLUMN last_sync_at TEXT;
ALTER TABLE inbox_items ADD COLUMN sync_error TEXT;
ALTER TABLE inbox_items ADD COLUMN sync_direction TEXT DEFAULT 'from_external';

-- Sync status constraint
CREATE TRIGGER check_sync_status_inbox_items
BEFORE INSERT ON inbox_items
FOR EACH ROW
WHEN NEW.sync_status NOT IN ('not_synced', 'pending', 'synced', 'failed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_status value');
END;

CREATE TRIGGER check_sync_status_inbox_items_update
BEFORE UPDATE ON inbox_items
FOR EACH ROW
WHEN NEW.sync_status NOT IN ('not_synced', 'pending', 'synced', 'failed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_status value');
END;

-- Sync direction constraint
CREATE TRIGGER check_sync_direction_inbox_items
BEFORE INSERT ON inbox_items
FOR EACH ROW
WHEN NEW.sync_direction NOT IN ('from_external', 'to_external', 'bidirectional')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_direction value');
END;

CREATE TRIGGER check_sync_direction_inbox_items_update
BEFORE UPDATE ON inbox_items
FOR EACH ROW
WHEN NEW.sync_direction NOT IN ('from_external', 'to_external', 'bidirectional')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_direction value');
END;

-- Indexes for sync queries
CREATE INDEX idx_inbox_items_external_id 
ON inbox_items(external_id) 
WHERE external_id IS NOT NULL;

CREATE INDEX idx_inbox_items_sync_status 
ON inbox_items(sync_status);

CREATE INDEX idx_inbox_items_sync_pending 
ON inbox_items(sync_status, last_sync_at) 
WHERE sync_status IN ('pending', 'failed');
```

**Column Descriptions:**

| Column | Type | Description |
|--------|------|-------------|
| `external_id` | TEXT | Apple Reminders ID (e.g., `apple_reminder_123`) |
| `sync_status` | TEXT | Current sync status: `not_synced`, `pending`, `synced`, `failed` |
| `last_sync_at` | TEXT | ISO 8601 timestamp of last sync attempt |
| `sync_error` | TEXT | Error message if sync failed |
| `sync_direction` | TEXT | Sync direction: `from_external`, `to_external`, `bidirectional` |

---

### 2.3 New Table: sync_config

Store user-level sync configuration for Apple services:

```sql
-- Migration: 012_create_sync_config.sql

CREATE TABLE sync_config (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    service_type TEXT NOT NULL,
    config_data TEXT NOT NULL,  -- JSON with encrypted credentials and settings
    enabled INTEGER NOT NULL DEFAULT 1,  -- Boolean: 0 or 1
    last_sync_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Unique constraint: one config per user per service
CREATE UNIQUE INDEX idx_sync_config_user_service 
ON sync_config(user_id, service_type);

-- Index for enabled services
CREATE INDEX idx_sync_config_enabled 
ON sync_config(service_type, enabled) 
WHERE enabled = 1;

-- Service type constraint
CREATE TRIGGER check_service_type_sync_config
BEFORE INSERT ON sync_config
FOR EACH ROW
WHEN NEW.service_type NOT IN ('apple_calendar', 'apple_reminders')
BEGIN
    SELECT RAISE(ABORT, 'Invalid service_type value');
END;

CREATE TRIGGER check_service_type_sync_config_update
BEFORE UPDATE ON sync_config
FOR EACH ROW
WHEN NEW.service_type NOT IN ('apple_calendar', 'apple_reminders')
BEGIN
    SELECT RAISE(ABORT, 'Invalid service_type value');
END;
```

**Column Descriptions:**

| Column | Type | Description |
|--------|------|-------------|
| `id` | TEXT | Primary key (UUID) |
| `user_id` | TEXT | Foreign key to users table |
| `service_type` | TEXT | Service type: `apple_calendar`, `apple_reminders` |
| `config_data` | TEXT | JSON with encrypted credentials and settings |
| `enabled` | INTEGER | Whether sync is enabled (0 or 1) |
| `last_sync_at` | TEXT | ISO 8601 timestamp of last successful sync |
| `created_at` | TEXT | ISO 8601 timestamp of creation |
| `updated_at` | TEXT | ISO 8601 timestamp of last update |

**config_data JSON Structure:**

```json
{
  "username": "user@icloud.com",
  "password_encrypted": "base64_encrypted_password",
  "calendar_name": "Opti",
  "reminders_list": "Inbox",
  "sync_time_range_days": 90,
  "auto_sync_enabled": true
}
```

---

### 2.4 New Table: sync_history

Track sync execution history for observability:

```sql
-- Migration: 013_create_sync_history.sql

CREATE TABLE sync_history (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    service_type TEXT NOT NULL,
    sync_type TEXT NOT NULL,  -- 'scheduled' | 'manual' | 'realtime'
    started_at TEXT NOT NULL,
    completed_at TEXT,
    duration_seconds INTEGER,
    status TEXT NOT NULL,  -- 'running' | 'success' | 'failed' | 'cancelled'
    result_data TEXT,  -- JSON with sync results
    error_code TEXT,
    error_message TEXT,
    correlation_id TEXT,  -- For linking to unified error storage
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Indexes for history queries
CREATE INDEX idx_sync_history_user_service 
ON sync_history(user_id, service_type, started_at DESC);

CREATE INDEX idx_sync_history_status 
ON sync_history(status, started_at DESC);

CREATE INDEX idx_sync_history_correlation 
ON sync_history(correlation_id) 
WHERE correlation_id IS NOT NULL;

-- Status constraint
CREATE TRIGGER check_status_sync_history
BEFORE INSERT ON sync_history
FOR EACH ROW
WHEN NEW.status NOT IN ('running', 'success', 'failed', 'cancelled')
BEGIN
    SELECT RAISE(ABORT, 'Invalid status value');
END;

CREATE TRIGGER check_status_sync_history_update
BEFORE UPDATE ON sync_history
FOR EACH ROW
WHEN NEW.status NOT IN ('running', 'success', 'failed', 'cancelled')
BEGIN
    SELECT RAISE(ABORT, 'Invalid status value');
END;

-- Service type constraint
CREATE TRIGGER check_service_type_sync_history
BEFORE INSERT ON sync_history
FOR EACH ROW
WHEN NEW.service_type NOT IN ('apple_calendar', 'apple_reminders')
BEGIN
    SELECT RAISE(ABORT, 'Invalid service_type value');
END;

CREATE TRIGGER check_service_type_sync_history_update
BEFORE UPDATE ON sync_history
FOR EACH ROW
WHEN NEW.service_type NOT IN ('apple_calendar', 'apple_reminders')
BEGIN
    SELECT RAISE(ABORT, 'Invalid service_type value');
END;

-- Sync type constraint
CREATE TRIGGER check_sync_type_sync_history
BEFORE INSERT ON sync_history
FOR EACH ROW
WHEN NEW.sync_type NOT IN ('scheduled', 'manual', 'realtime')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_type value');
END;

CREATE TRIGGER check_sync_type_sync_history_update
BEFORE UPDATE ON sync_history
FOR EACH ROW
WHEN NEW.sync_type NOT IN ('scheduled', 'manual', 'realtime')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_type value');
END;
```

**Column Descriptions:**

| Column | Type | Description |
|--------|------|-------------|
| `id` | TEXT | Primary key (UUID) |
| `user_id` | TEXT | Foreign key to users table |
| `service_type` | TEXT | Service type: `apple_calendar`, `apple_reminders` |
| `sync_type` | TEXT | Sync trigger: `scheduled`, `manual`, `realtime` |
| `started_at` | TEXT | ISO 8601 timestamp of sync start |
| `completed_at` | TEXT | ISO 8601 timestamp of sync completion |
| `duration_seconds` | INTEGER | Sync duration in seconds |
| `status` | TEXT | Sync status: `running`, `success`, `failed`, `cancelled` |
| `result_data` | TEXT | JSON with sync results (counts, errors, etc.) |
| `error_code` | TEXT | Error code if sync failed |
| `error_message` | TEXT | Error message if sync failed |
| `correlation_id` | TEXT | Correlation ID for unified error storage |
| `created_at` | TEXT | ISO 8601 timestamp of creation |

**result_data JSON Structure:**

```json
{
  "events_fetched": 12,
  "events_imported": 3,
  "events_pushed": 2,
  "events_updated": 1,
  "events_skipped": 6,
  "errors": [
    {
      "entity_id": "slot_123",
      "error_code": "validation_error",
      "message": "Invalid event duration"
    }
  ]
}
```

---

## 3. Migration Strategy

### 3.1 Migration Order

1. `010_add_ios_sync_to_calendar_slots.sql`
2. `011_add_ios_sync_to_inbox_items.sql`
3. `012_create_sync_config.sql`
4. `013_create_sync_history.sql`

### 3.2 Rollback Strategy

Each migration should have a corresponding rollback script:

```sql
-- Rollback: 010_add_ios_sync_to_calendar_slots.sql

-- Drop indexes
DROP INDEX IF EXISTS idx_calendar_slots_sync_pending;
DROP INDEX IF EXISTS idx_calendar_slots_sync_status;
DROP INDEX IF EXISTS idx_calendar_slots_external_id;

-- Drop triggers
DROP TRIGGER IF EXISTS check_sync_direction_calendar_slots_update;
DROP TRIGGER IF EXISTS check_sync_direction_calendar_slots;
DROP TRIGGER IF EXISTS check_sync_status_calendar_slots_update;
DROP TRIGGER IF EXISTS check_sync_status_calendar_slots;

-- Remove columns (SQLite limitation: requires table recreation)
-- For SQLite, we would need to:
-- 1. Create new table without sync columns
-- 2. Copy data
-- 3. Drop old table
-- 4. Rename new table
-- This is complex, so document as "forward-only migration" for MVP
```

**Note:** SQLite does not support `ALTER TABLE DROP COLUMN` directly. For MVP, these migrations are considered forward-only. If rollback is needed, it requires table recreation.

---

## 4. Data Integrity Constraints

### 4.1 Sync Status Lifecycle

Valid sync status transitions:

```
not_synced → pending → synced
not_synced → pending → failed
failed → pending → synced
synced → pending → synced (re-sync)
synced → pending → failed
```

### 4.2 External ID Uniqueness

While `external_id` is not globally unique (different users can have the same Apple event ID), it should be unique within a user's scope:

```sql
-- This constraint is enforced at the application level, not database level
-- Reason: SQLite partial unique indexes are complex with NULL values
```

### 4.3 Sync History Retention

Sync history should be retained for a reasonable period (e.g., 90 days) and then archived or deleted:

```sql
-- Cleanup query (run periodically)
DELETE FROM sync_history 
WHERE started_at < datetime('now', '-90 days');
```

---

## 5. Query Patterns

### 5.1 Find Slots Pending Sync

```sql
SELECT id, title, start_time, end_time, sync_status, sync_error
FROM calendar_slots
WHERE sync_status IN ('pending', 'failed')
  AND user_id = ?
ORDER BY last_sync_at ASC NULLS FIRST
LIMIT 100;
```

### 5.2 Find Slots by External ID

```sql
SELECT id, title, start_time, end_time, sync_status
FROM calendar_slots
WHERE external_id = ?
  AND user_id = ?;
```

### 5.3 Get Sync Configuration

```sql
SELECT id, service_type, config_data, enabled, last_sync_at
FROM sync_config
WHERE user_id = ?
  AND service_type = ?;
```

### 5.4 Get Recent Sync History

```sql
SELECT id, service_type, sync_type, started_at, completed_at, 
       duration_seconds, status, result_data, error_message
FROM sync_history
WHERE user_id = ?
  AND service_type = ?
ORDER BY started_at DESC
LIMIT 20;
```

### 5.5 Get Sync Statistics

```sql
SELECT 
    service_type,
    COUNT(*) as total_syncs,
    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful_syncs,
    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed_syncs,
    AVG(duration_seconds) as avg_duration_seconds,
    MAX(started_at) as last_sync_at
FROM sync_history
WHERE user_id = ?
  AND started_at >= datetime('now', '-7 days')
GROUP BY service_type;
```

---

## 6. Performance Considerations

### 6.1 Index Usage

All indexes are designed for common query patterns:
- Lookup by external_id (for matching Apple entities)
- Filter by sync_status (for finding pending/failed syncs)
- Sort by last_sync_at (for retry prioritization)
- Filter by service_type and user_id (for user-specific queries)

### 6.2 JSON Storage

`config_data` and `result_data` are stored as JSON text. For MVP, we use simple JSON parsing in the application layer. Future optimization could use SQLite JSON functions if query performance becomes an issue.

### 6.3 Sync History Growth

Sync history table will grow over time. Implement periodic cleanup:
- Retain last 90 days of history
- Archive older records if needed for analytics
- Consider partitioning by date if volume becomes large

---

## 7. Security Considerations

### 7.1 Credential Encryption

`config_data` contains encrypted passwords. Encryption is handled at the application layer using Fernet symmetric encryption:

```python
from cryptography.fernet import Fernet

# Encrypt password before storing
cipher = Fernet(encryption_key)
encrypted_password = cipher.encrypt(password.encode())

# Store in config_data JSON
config_data = {
    "username": username,
    "password_encrypted": encrypted_password.decode('utf-8'),
    ...
}
```

### 7.2 Sensitive Data in Logs

Ensure that:
- Passwords are never logged
- External IDs are safe to log (they're not sensitive)
- Error messages don't contain credentials

---

## 8. Testing Data

### 8.1 Test Fixtures

```sql
-- Test user
INSERT INTO users (id, email, created_at, updated_at)
VALUES ('test_user_1', 'test@example.com', datetime('now'), datetime('now'));

-- Test sync config
INSERT INTO sync_config (id, user_id, service_type, config_data, enabled, created_at, updated_at)
VALUES (
    'sync_config_1',
    'test_user_1',
    'apple_calendar',
    '{"username": "test@icloud.com", "password_encrypted": "encrypted_value", "calendar_name": "Opti"}',
    1,
    datetime('now'),
    datetime('now')
);

-- Test calendar slot with sync metadata
INSERT INTO calendar_slots (
    id, user_id, title, start_time, end_time, slot_type,
    external_id, sync_status, last_sync_at, sync_direction,
    created_at, updated_at
)
VALUES (
    'slot_1',
    'test_user_1',
    'Test Event',
    datetime('now', '+1 hour'),
    datetime('now', '+2 hours'),
    'scheduled',
    'apple_evt_123',
    'synced',
    datetime('now'),
    'bidirectional',
    datetime('now'),
    datetime('now')
);

-- Test sync history
INSERT INTO sync_history (
    id, user_id, service_type, sync_type, started_at, completed_at,
    duration_seconds, status, result_data, created_at
)
VALUES (
    'sync_hist_1',
    'test_user_1',
    'apple_calendar',
    'manual',
    datetime('now', '-1 hour'),
    datetime('now', '-1 hour', '+15 seconds'),
    15,
    'success',
    '{"events_fetched": 5, "events_imported": 2, "events_pushed": 1, "errors": []}',
    datetime('now', '-1 hour')
);
```

---

## 9. Schema Verification Queries

### 9.1 Verify Sync Columns Exist

```sql
PRAGMA table_info(calendar_slots);
-- Should show: external_id, sync_status, last_sync_at, sync_error, sync_direction

PRAGMA table_info(inbox_items);
-- Should show: external_id, sync_status, last_sync_at, sync_error, sync_direction
```

### 9.2 Verify Indexes Exist

```sql
SELECT name, tbl_name, sql 
FROM sqlite_master 
WHERE type = 'index' 
  AND tbl_name IN ('calendar_slots', 'inbox_items', 'sync_config', 'sync_history')
ORDER BY tbl_name, name;
```

### 9.3 Verify Triggers Exist

```sql
SELECT name, tbl_name, sql 
FROM sqlite_master 
WHERE type = 'trigger' 
  AND tbl_name IN ('calendar_slots', 'inbox_items', 'sync_config', 'sync_history')
ORDER BY tbl_name, name;
```

---

**End of Database Schema Document**
