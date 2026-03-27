# Apple Calendar Sync Setup Guide

**Audience:** Operator (Sergey)  
**Context:** current active Apple integration surface  
**Last Updated:** 2026-03-27

---

## Current Product Truth

Active Apple sync surface is now **Apple Calendar only**.

- **Opti backend** is the source of truth
- **Apple Calendar** is the outbound visual/projection layer for **Opti-owned plan blocks**
- **Imported Apple Calendar events remain external and read-only in Opti**
- Projected Opti events are rebuilt by **delete/recreate for target days**, not preserved by merge semantics
- If an Opti-owned projected day becomes empty, sync removes previously exported Opti projection events for that day
- Projection cleanup is limited to **Opti-owned exported events within the sync window**
- **Apple Reminders is no longer part of the active product/runtime surface**
- Historical reminders-related code/docs may still exist in the repo, but should not be treated as current setup guidance

This guide documents only the active calendar path.

---

## Prerequisites

1. **Apple ID with iCloud Calendar enabled**
   - Verify Calendar is accessible in iCloud

2. **App-specific password**
   - Generate at https://appleid.apple.com/account/manage
   - Security → App-Specific Passwords
   - Suggested label: `Opti Sync`

3. **Opti API server running**
   - Backend available at `http://localhost:8000`

---

## 1. Configure Apple Calendar Sync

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

Notes:
- `calendar_name` must match a real iCloud calendar
- validation checks the selected calendar during config

---

## 2. Verify Configuration

```bash
curl http://localhost:8000/api/v1/sync/apple/config
```

**Expected response shape:**
```json
{
  "calendar": {
    "enabled": true,
    "configured": true,
    "calendar_name": "Opti",
    "last_sync_at": null,
    "sync_status": "not_configured"
  }
}
```

Important:
- only `calendar` is expected here
- if you see old reminders examples elsewhere, treat them as historical/stale documentation

---

## 3. Trigger Manual Calendar Sync

```bash
curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/sync
```

---

## 4. Inspect Runtime State

**Status:**
```bash
curl http://localhost:8000/api/v1/sync/apple/status
```

**Stats:**
```bash
curl http://localhost:8000/api/v1/sync/apple/stats
```

**History:**
```bash
curl http://localhost:8000/api/v1/sync/apple/history?limit=10
```

**Imported/exported calendar slots:**
```bash
sqlite3 opti.db "SELECT id, title, external_id, sync_status, sync_direction FROM calendar_slots WHERE external_id IS NOT NULL LIMIT 10;"
```

Interpretation:
- `sync_direction='from_external'` = imported Apple event, external/read-only in Opti
- `sync_direction='to_external'` = Opti-owned slot eligible for Apple Calendar projection
- label strings may differ by API surface; rely on the behavior boundary above rather than expecting one identical source label everywhere

---

## 5. Orchestration Integration

Apple Calendar sync remains wired into daily orchestration via `ios_calendar_sync`.

Use:
```bash
curl http://localhost:8000/api/v1/orchestration/runs?limit=1
```

Look for:
- `ios_calendar_sync`

Do **not** expect `ios_reminders_sync` on the active product path.

---

## 6. Disable or Remove Calendar Sync

**Disable:**
```bash
curl -X PATCH http://localhost:8000/api/v1/sync/apple/config \
  -H "Content-Type: application/json" \
  -d '{
    "service_type": "apple_calendar",
    "enabled": false
  }'
```

**Delete config:**
```bash
curl -X DELETE http://localhost:8000/api/v1/sync/apple/config/apple_calendar
```

---

## Related Docs

- `docs/apple_sync_troubleshooting.md`
- `docs/STAGE11_PASS1_STATUS.md`
- `docs/STAGE11_PASS2_STATUS.md`
- `docs/STAGE11_PASS3_STATUS.md`

This setup guide reflects the completed Stage 11 PASS 3 semantics. Do not interpret older docs that describe broader bidirectional/merge-preserving behavior as the active product truth.
