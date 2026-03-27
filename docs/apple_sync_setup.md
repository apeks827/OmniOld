# Apple Sync Setup Guide

**Audience:** Operator (Sergey)  
**Context:** Stage 10 iOS ecosystem bridge  
**Last Updated:** 2026-03-27

---

## Prerequisites

1. **Apple ID with iCloud enabled**
   - Calendar and Reminders must be enabled in iCloud settings
   - Verify at https://www.icloud.com that Calendar and Reminders are accessible

2. **App-specific password**
   - Generate at https://appleid.apple.com/account/manage
   - Navigate to Security → App-Specific Passwords
   - Create new password with label "Opti Sync"
   - Format: `xxxx-xxxx-xxxx-xxxx` (16 characters with dashes)

3. **Opti API server running**
   - Backend must be accessible at `http://localhost:8000` or configured host
   - Database migrations 0018-0021 must be applied

---

## Setup Steps

### 1. Configure Apple Calendar Sync

```bash
curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/config \
  -H "Content-Type: application/json" \
  -d '{
    "username": "your-apple-id@icloud.com",
    "password": "xxxx-xxxx-xxxx-xxxx",
    "calendar_name": "Opti",
    "sync_time_range_days": 90,
    "enabled": true
  }'
```

**Expected response:**
```json
{
  "success": true,
  "message": "Apple Calendar sync configured successfully",
  "config": {
    "service_type": "apple_calendar",
    "calendar_name": "Opti",
    "enabled": true
  }
}
```

**Notes:**
- `calendar_name` must match an existing calendar in your iCloud account
- If calendar doesn't exist, API will return validation error with list of available calendars
- `sync_time_range_days` controls how far back to sync (default: 90 days)

---

### 2. Configure Apple Reminders Sync

```bash
curl -X POST http://localhost:8000/api/v1/sync/apple/reminders/config \
  -H "Content-Type: application/json" \
  -d '{
    "username": "your-apple-id@icloud.com",
    "password": "xxxx-xxxx-xxxx-xxxx",
    "reminders_list": "Inbox",
    "enabled": true
  }'
```

**Expected response:**
```json
{
  "success": true,
  "message": "Apple Reminders sync configured successfully",
  "config": {
    "service_type": "apple_reminders",
    "reminders_list": "Inbox",
    "enabled": true
  }
}
```

**Notes:**
- `reminders_list` must match an existing list in Apple Reminders
- Only incomplete reminders are imported
- Reminders sync is import-only (Opti → Apple not supported in MVP)

---

### 3. Verify Configuration

```bash
curl http://localhost:8000/api/v1/sync/apple/config
```

**Expected response:**
```json
{
  "calendar": {
    "enabled": true,
    "configured": true,
    "calendar_name": "Opti",
    "last_sync_at": null,
    "sync_status": "not_synced"
  },
  "reminders": {
    "enabled": true,
    "configured": true,
    "reminders_list": "Inbox",
    "last_sync_at": null,
    "sync_status": "not_synced"
  }
}
```

---

### 4. Trigger Initial Manual Sync

**Calendar sync:**
```bash
curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/sync
```

**Reminders sync:**
```bash
curl -X POST http://localhost:8000/api/v1/sync/apple/reminders/sync
```

**Expected response (success):**
```json
{
  "service_type": "apple_calendar",
  "sync_type": "manual",
  "status": "success",
  "started_at": "2026-03-27T05:00:00Z",
  "completed_at": "2026-03-27T05:00:12Z",
  "duration_seconds": 12,
  "metrics": {
    "events_imported": 5,
    "events_exported": 2,
    "events_updated": 1,
    "events_skipped": 3
  }
}
```

---

### 5. Verify Sync Results

**Check sync status:**
```bash
curl http://localhost:8000/api/v1/sync/apple/status
```

**Check imported calendar events:**
```bash
sqlite3 opti.db "SELECT id, title, external_id, sync_status FROM calendar_slots WHERE external_id IS NOT NULL LIMIT 5;"
```

**Check imported reminders:**
```bash
sqlite3 opti.db "SELECT id, title, source, external_id FROM inbox_items WHERE source = 'apple_reminders' LIMIT 5;"
```

---

## Daily Automatic Sync

Once configured and enabled, sync runs automatically as part of daily orchestration at 06:00 Moscow time.

**Verify orchestration integration:**
```bash
# Check latest orchestration run
curl http://localhost:8000/api/v1/orchestration/runs?limit=1

# Look for steps: ios_calendar_sync, ios_reminders_sync
# Status should be "success" or "skipped" (if disabled)
```

**Check sync history:**
```bash
curl http://localhost:8000/api/v1/sync/apple/history?limit=10
```

---

## Disabling Sync

**Disable calendar sync (keeps config, stops execution):**
```bash
curl -X PATCH http://localhost:8000/api/v1/sync/apple/config \
  -H "Content-Type: application/json" \
  -d '{
    "service_type": "apple_calendar",
    "enabled": false
  }'
```

**Delete calendar sync config (removes credentials):**
```bash
curl -X DELETE http://localhost:8000/api/v1/sync/apple/config/apple_calendar
```

---

## Security Notes

1. **Credentials are encrypted at rest**
   - Stored in `sync_config` table using Fernet encryption
   - Encryption key derived from `settings.secret_key`

2. **App-specific passwords are recommended**
   - Never use your main Apple ID password
   - App-specific passwords can be revoked individually

3. **Read-only enforcement**
   - Events imported from Apple Calendar are marked read-only
   - Attempts to edit imported events via API return 409 Conflict

---

## Next Steps

After successful setup:
1. Monitor first few automatic syncs via orchestration history
2. Check sync_history for any errors or warnings
3. Verify imported events appear correctly in Opti UI
4. See `docs/apple_sync_troubleshooting.md` if issues occur

---

## API Reference

Full API documentation: `docs/STAGE10_API_CONTRACTS.md`

Key endpoints:
- `POST /api/v1/sync/apple/calendar/config` - Configure calendar sync
- `POST /api/v1/sync/apple/reminders/config` - Configure reminders sync
- `GET /api/v1/sync/apple/config` - Get current config
- `PATCH /api/v1/sync/apple/config` - Enable/disable sync
- `DELETE /api/v1/sync/apple/config/{service_type}` - Delete config
- `POST /api/v1/sync/apple/calendar/sync` - Manual calendar sync
- `POST /api/v1/sync/apple/reminders/sync` - Manual reminders sync
- `GET /api/v1/sync/apple/status` - Get sync status
- `GET /api/v1/sync/apple/history` - Get sync history
