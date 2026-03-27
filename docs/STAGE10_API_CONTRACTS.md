# Stage 10 Apple Sync API Contracts

**Last Updated:** 2026-03-27  
**Status:** historical reference with Stage 11 PASS 2 truth corrections

---

## Important Current Truth

This document originally described a broader Apple Calendar + Apple Reminders sync surface.
That is no longer the active product/runtime truth.

### Active runtime/product surface now

- `POST /api/v1/sync/apple/calendar/config`
- `GET /api/v1/sync/apple/config` → calendar only
- `PATCH /api/v1/sync/apple/config` → calendar only
- `DELETE /api/v1/sync/apple/config/apple_calendar`
- `POST /api/v1/sync/apple/calendar/sync`
- `GET /api/v1/sync/apple/status` → calendar only
- `GET /api/v1/sync/apple/stats` → calendar only
- `GET /api/v1/sync/apple/history` → active surface is calendar only
- `GET /api/v1/sync/apple/history/{sync_id}` → non-calendar legacy entries are quarantined from active surface

### Not part of the active surface anymore

- `POST /api/v1/sync/apple/reminders/config`
- `POST /api/v1/sync/apple/reminders/sync`
- reminders entries in config/status/stats examples
- reminders as an active operator-facing sync service

If you need current behavior, use `docs/apple_sync_setup.md` plus the implementation in:
- `opti/api/v1/sync.py`
- `opti/domains/sync/service.py`
- `opti/domains/orchestration/pipeline_definitions.py`
- `opti/domains/orchestration/registry.py`

---

## Calendar Configuration Contract

**Endpoint:** `POST /api/v1/sync/apple/calendar/config`

**Request:**
```json
{
  "username": "user@icloud.com",
  "password": "xxxx-xxxx-xxxx-xxxx",
  "calendar_name": "Opti",
  "enabled": true
}
```

**Response:**
```json
{
  "success": true,
  "message": "Apple Calendar sync configured successfully",
  "config": {
    "service_type": "apple_calendar",
    "calendar_name": "Opti",
    "enabled": true,
    "configured_at": "2026-03-27T00:00:00Z"
  }
}
```

---

## Get Sync Configuration

**Endpoint:** `GET /api/v1/sync/apple/config`

**Response:**
```json
{
  "calendar": {
    "enabled": true,
    "configured": true,
    "calendar_name": "Opti",
    "last_sync_at": "2026-03-27T06:00:00Z",
    "sync_status": "success"
  }
}
```

---

## Update Sync Configuration

**Endpoint:** `PATCH /api/v1/sync/apple/config`

Only `apple_calendar` is part of the active surface.
Requests targeting `apple_reminders` should be treated as not part of the active product surface.

---

## Delete Sync Configuration

**Endpoint:** `DELETE /api/v1/sync/apple/config/{service_type}`

Only `apple_calendar` is active.

---

## Manual Calendar Sync

**Endpoint:** `POST /api/v1/sync/apple/calendar/sync`

**Response shape:**
```json
{
  "success": true,
  "sync_id": "sync_calendar_20260327_000000",
  "started_at": "2026-03-27T00:00:00Z",
  "completed_at": "2026-03-27T00:00:15Z",
  "duration_seconds": 15,
  "result": {
    "events_fetched": 12,
    "events_imported": 3,
    "events_pushed": 2,
    "events_updated": 1,
    "events_skipped": 6,
    "errors": []
  }
}
```

---

## Status / Stats / History

### `GET /api/v1/sync/apple/status`
Returns calendar-only active runtime status.

### `GET /api/v1/sync/apple/stats`
Returns calendar-only aggregate stats.

### `GET /api/v1/sync/apple/history`
Calendar-only active history surface.

### `GET /api/v1/sync/apple/history/{sync_id}`
Calendar-only active detail surface. Legacy non-calendar rows are intentionally hidden from operator/runtime contract.

---

## Historical Note

Older reminders examples in prior revisions of this document described an earlier Stage 10 direction and should be treated as historical, not current product truth.

Stage 11 PASS 2 intentionally removes Apple Reminders from the active runtime/docs surface while preserving Apple Calendar.
