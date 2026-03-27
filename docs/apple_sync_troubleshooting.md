# Apple Sync Troubleshooting Guide

**Audience:** Operator (Sergey)  
**Context:** Stage 10 iOS ecosystem bridge  
**Last Updated:** 2026-03-27

---

## Common Issues

### 1. Authentication Failed

**Symptom:**
```json
{
  "success": false,
  "error": {
    "code": "auth_failed",
    "message": "Failed to authenticate with Apple Calendar"
  }
}
```

**Possible causes:**
- Invalid app-specific password
- App-specific password expired or revoked
- Two-factor authentication blocking access
- Apple ID locked or suspended

**Resolution:**
1. Verify credentials at https://www.icloud.com
2. Generate new app-specific password at https://appleid.apple.com/account/manage
3. Reconfigure sync with new password:
   ```bash
   curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/config \
     -H "Content-Type: application/json" \
     -d '{
       "username": "your-apple-id@icloud.com",
       "password": "new-xxxx-xxxx-xxxx-xxxx",
       "calendar_name": "Opti",
       "enabled": true
     }'
   ```

---

### 2. Calendar/List Not Found

**Symptom:**
```json
{
  "success": false,
  "error": {
    "code": "validation_error",
    "message": "Calendar 'Opti' not found",
    "details": {
      "available_calendars": ["Personal", "Work", "Family"]
    }
  }
}
```

**Possible causes:**
- Calendar name typo
- Calendar was deleted or renamed in iCloud
- Calendar not shared with the authenticated account

**Resolution:**
1. Check available calendars in error response
2. Reconfigure with correct calendar name:
   ```bash
   curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/config \
     -H "Content-Type: application/json" \
     -d '{
       "username": "your-apple-id@icloud.com",
       "password": "xxxx-xxxx-xxxx-xxxx",
       "calendar_name": "Personal",
       "enabled": true
     }'
   ```

---

### 3. Network Timeout

**Symptom:**
```json
{
  "service_type": "apple_calendar",
  "status": "failed",
  "error": {
    "code": "sync_failed",
    "message": "Calendar sync failed",
    "details": "Network timeout after 30s"
  }
}
```

**Possible causes:**
- Slow network connection
- iCloud servers temporarily unavailable
- Firewall blocking CalDAV traffic (port 443)

**Resolution:**
1. Check network connectivity: `curl -I https://caldav.icloud.com`
2. Retry sync manually:
   ```bash
   curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/sync
   ```
3. If persistent, check firewall rules for HTTPS/CalDAV access

---

### 4. Sync Skipped in Orchestration

**Symptom:**
Orchestration run shows:
```json
{
  "step": "ios_calendar_sync",
  "status": "skipped",
  "reason": "not_configured_or_disabled"
}
```

**Possible causes:**
- Sync not configured yet
- Sync explicitly disabled via API

**Resolution:**
1. Check current config:
   ```bash
   curl http://localhost:8000/api/v1/sync/apple/config
   ```
2. If `configured: false`, run setup (see `docs/apple_sync_setup.md`)
3. If `enabled: false`, re-enable:
   ```bash
   curl -X PATCH http://localhost:8000/api/v1/sync/apple/config \
     -H "Content-Type: application/json" \
     -d '{"service_type": "apple_calendar", "enabled": true}'
   ```

---

### 5. Duplicate Events Created

**Symptom:**
Same event appears multiple times in Opti after sync.

**Possible causes:**
- External ID not properly persisted
- Event UID collision (rare)
- Manual duplicate creation before sync

**Resolution:**
1. Check external_id mapping:
   ```bash
   sqlite3 opti.db "SELECT id, title, external_id, sync_status FROM calendar_slots WHERE title LIKE '%duplicate%';"
   ```
2. If external_id is NULL, sync metadata wasn't persisted correctly
3. Delete duplicates manually via API or database
4. Re-run sync to restore proper mapping

---

### 6. Imported Event Cannot Be Edited

**Symptom:**
API returns 409 Conflict when trying to update imported event.

**Expected behavior:**
This is intentional. Events imported from Apple Calendar are read-only in Opti.

**Rationale:**
- Prevents sync conflicts
- Maintains Apple Calendar as source of truth for imported events
- Opti-created events remain fully editable

**Workaround:**
Edit the event in Apple Calendar app, then re-sync to pull changes into Opti.

---

### 7. Sync History Shows Repeated Failures

**Symptom:**
```bash
curl http://localhost:8000/api/v1/sync/apple/history?limit=10
```
Shows multiple consecutive failed syncs.

**Resolution:**
1. Check latest error details:
   ```bash
   curl http://localhost:8000/api/v1/sync/apple/history | jq '.history[0]'
   ```
2. If auth error: regenerate app-specific password and reconfigure
3. If network error: check connectivity and retry
4. If persistent: disable sync temporarily to prevent credential lockout:
   ```bash
   curl -X PATCH http://localhost:8000/api/v1/sync/apple/config \
     -H "Content-Type: application/json" \
     -d '{"service_type": "apple_calendar", "enabled": false}'
   ```

---

## Diagnostic Commands

### Check Sync Status
```bash
curl http://localhost:8000/api/v1/sync/apple/status
```

### View Recent Sync History
```bash
curl http://localhost:8000/api/v1/sync/apple/history?limit=10
```

### Get Sync Statistics
```bash
curl http://localhost:8000/api/v1/sync/apple/stats
```

### Check Orchestration Integration
```bash
# Get latest orchestration run
curl http://localhost:8000/api/v1/orchestration/runs?limit=1

# Look for ios_calendar_sync and ios_reminders_sync steps
# Status should be "success", "skipped", or "failed"
```

### Inspect Database State
```bash
# Check sync config
sqlite3 opti.db "SELECT service_type, enabled, last_sync_at FROM sync_config;"

# Check imported calendar events
sqlite3 opti.db "SELECT COUNT(*) FROM calendar_slots WHERE external_id IS NOT NULL;"

# Check imported reminders
sqlite3 opti.db "SELECT COUNT(*) FROM inbox_items WHERE source = 'apple_reminders';"

# Check recent sync history
sqlite3 opti.db "SELECT service_type, status, started_at, duration_seconds FROM sync_history ORDER BY started_at DESC LIMIT 5;"
```

---

## Known Limitations (MVP)

1. **Reminders are import-only**
   - Opti → Apple Reminders sync not implemented
   - Completing a reminder in Opti does not mark it complete in Apple

2. **Single calendar/list per service**
   - One calendar for Calendar sync
   - One list for Reminders sync
   - Multi-calendar support deferred to future enhancement

3. **No recurring event support**
   - Recurring events are imported as individual instances
   - Recurrence rules not preserved

4. **No push notifications**
   - Sync runs on schedule (daily orchestration at 06:00)
   - Manual trigger via API only

5. **Simple duplicate detection**
   - By external_id (primary) or title+time (fallback)
   - Edge cases with identical events may create duplicates

---

## Error Codes Reference

| Code | Meaning | Action |
|------|---------|--------|
| `auth_failed` | Invalid credentials | Regenerate app-specific password |
| `validation_error` | Invalid config (calendar not found, etc.) | Check error details, fix config |
| `sync_failed` | Sync execution failed | Check error message, retry |
| `network_error` | Network connectivity issue | Check connection, retry later |
| `not_configured` | Sync not set up yet | Run configuration steps |

---

## Getting Help

If issues persist after following this guide:

1. Check sync history for error patterns:
   ```bash
   curl http://localhost:8000/api/v1/sync/apple/history?limit=20
   ```

2. Check orchestration logs:
   ```bash
   tail -f logs/daily-orchestration-$(date +%Y%m%d).log
   ```

3. Inspect database state directly (see Diagnostic Commands above)

4. Disable sync temporarily to prevent credential lockout if auth errors repeat

---

## Related Documentation

- `docs/apple_sync_setup.md` - Initial setup guide (this document)
- `docs/STAGE10_API_CONTRACTS.md` - Full API reference
- `docs/STAGE10_DATABASE_SCHEMA.md` - Database schema details
- `docs/STAGE10_IMPLEMENTATION_STATUS.md` - Implementation status and known issues
