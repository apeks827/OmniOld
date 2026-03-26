# Stage 10: iOS Ecosystem Bridge - API Contracts

**Version:** 1.0  
**Last Updated:** 2026-03-27  
**Status:** Design Phase

This document defines the exact API contracts for Stage 10 iOS Calendar/Reminders integration.

---

## 1. Configuration API

### 1.1 Configure Apple Calendar Sync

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

**Response (Success):**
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

**Response (Auth Failure):**
```json
{
  "success": false,
  "error": {
    "code": "auth_failed",
    "message": "Failed to authenticate with Apple Calendar. Please check your credentials.",
    "details": "Invalid app-specific password"
  }
}
```

**Response (Network Failure):**
```json
{
  "success": false,
  "error": {
    "code": "network_error",
    "message": "Unable to connect to Apple Calendar service",
    "details": "Connection timeout after 30 seconds"
  }
}
```

---

### 1.2 Configure Apple Reminders Sync

**Endpoint:** `POST /api/v1/sync/apple/reminders/config`

**Request:**
```json
{
  "username": "user@icloud.com",
  "password": "xxxx-xxxx-xxxx-xxxx",
  "reminders_list": "Inbox",
  "enabled": true
}
```

**Response (Success):**
```json
{
  "success": true,
  "message": "Apple Reminders sync configured successfully",
  "config": {
    "service_type": "apple_reminders",
    "reminders_list": "Inbox",
    "enabled": true,
    "configured_at": "2026-03-27T00:00:00Z"
  }
}
```

---

### 1.3 Get Sync Configuration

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
  },
  "reminders": {
    "enabled": true,
    "configured": true,
    "reminders_list": "Inbox",
    "last_sync_at": "2026-03-27T06:00:00Z",
    "sync_status": "success"
  }
}
```

**Response (Not Configured):**
```json
{
  "calendar": {
    "enabled": false,
    "configured": false,
    "calendar_name": null,
    "last_sync_at": null,
    "sync_status": "not_configured"
  },
  "reminders": {
    "enabled": false,
    "configured": false,
    "reminders_list": null,
    "last_sync_at": null,
    "sync_status": "not_configured"
  }
}
```

---

### 1.4 Update Sync Configuration

**Endpoint:** `PATCH /api/v1/sync/apple/config`

**Request:**
```json
{
  "service_type": "apple_calendar",
  "enabled": false
}
```

**Response:**
```json
{
  "success": true,
  "message": "Sync configuration updated",
  "config": {
    "service_type": "apple_calendar",
    "enabled": false,
    "updated_at": "2026-03-27T00:00:00Z"
  }
}
```

---

### 1.5 Delete Sync Configuration

**Endpoint:** `DELETE /api/v1/sync/apple/config/{service_type}`

**Path Parameters:**
- `service_type`: `apple_calendar` | `apple_reminders`

**Response:**
```json
{
  "success": true,
  "message": "Apple Calendar sync configuration deleted"
}
```

---

## 2. Manual Sync API

### 2.1 Trigger Calendar Sync

**Endpoint:** `POST /api/v1/sync/apple/calendar/sync`

**Request (Optional):**
```json
{
  "force": false,
  "time_range": {
    "start": "2026-03-01T00:00:00Z",
    "end": "2026-04-30T23:59:59Z"
  }
}
```

**Response (Success):**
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

**Response (Partial Success with Errors):**
```json
{
  "success": true,
  "sync_id": "sync_calendar_20260327_000000",
  "started_at": "2026-03-27T00:00:00Z",
  "completed_at": "2026-03-27T00:00:15Z",
  "duration_seconds": 15,
  "result": {
    "events_fetched": 12,
    "events_imported": 2,
    "events_pushed": 1,
    "events_updated": 1,
    "events_skipped": 6,
    "errors": [
      {
        "event_id": "evt_123",
        "error_code": "validation_error",
        "message": "Invalid event duration"
      }
    ]
  }
}
```

**Response (Failure):**
```json
{
  "success": false,
  "error": {
    "code": "sync_failed",
    "message": "Calendar sync failed",
    "details": "Network timeout while fetching events"
  }
}
```

---

### 2.2 Trigger Reminders Sync

**Endpoint:** `POST /api/v1/sync/apple/reminders/sync`

**Request (Optional):**
```json
{
  "force": false,
  "completed_since": "2026-03-20T00:00:00Z"
}
```

**Response (Success):**
```json
{
  "success": true,
  "sync_id": "sync_reminders_20260327_000000",
  "started_at": "2026-03-27T00:00:00Z",
  "completed_at": "2026-03-27T00:00:10Z",
  "duration_seconds": 10,
  "result": {
    "reminders_fetched": 8,
    "reminders_imported": 5,
    "reminders_skipped": 3,
    "errors": []
  }
}
```

---

## 3. Sync Status API

### 3.1 Get Overall Sync Status

**Endpoint:** `GET /api/v1/sync/apple/status`

**Response:**
```json
{
  "calendar": {
    "enabled": true,
    "last_sync_at": "2026-03-27T06:00:00Z",
    "sync_status": "success",
    "next_scheduled_sync": "2026-03-28T06:00:00Z",
    "stats": {
      "total_syncs": 45,
      "successful_syncs": 43,
      "failed_syncs": 2,
      "success_rate": 95.6
    },
    "last_error": null
  },
  "reminders": {
    "enabled": true,
    "last_sync_at": "2026-03-27T06:00:00Z",
    "sync_status": "success",
    "next_scheduled_sync": "2026-03-28T06:00:00Z",
    "stats": {
      "total_syncs": 45,
      "successful_syncs": 45,
      "failed_syncs": 0,
      "success_rate": 100.0
    },
    "last_error": null
  }
}
```

**Response (With Errors):**
```json
{
  "calendar": {
    "enabled": true,
    "last_sync_at": "2026-03-27T06:00:00Z",
    "sync_status": "failed",
    "next_scheduled_sync": "2026-03-28T06:00:00Z",
    "stats": {
      "total_syncs": 45,
      "successful_syncs": 42,
      "failed_syncs": 3,
      "success_rate": 93.3
    },
    "last_error": {
      "timestamp": "2026-03-27T06:00:00Z",
      "error_code": "auth_failed",
      "message": "Authentication failed. Please check credentials."
    }
  },
  "reminders": {
    "enabled": true,
    "last_sync_at": "2026-03-27T06:00:00Z",
    "sync_status": "success",
    "next_scheduled_sync": "2026-03-28T06:00:00Z",
    "stats": {
      "total_syncs": 45,
      "successful_syncs": 45,
      "failed_syncs": 0,
      "success_rate": 100.0
    },
    "last_error": null
  }
}
```

---

### 3.2 Get Sync History

**Endpoint:** `GET /api/v1/sync/apple/history`

**Query Parameters:**
- `service_type`: `apple_calendar` | `apple_reminders` | `all` (default: `all`)
- `status`: `success` | `failed` | `all` (default: `all`)
- `limit`: integer (default: 20, max: 100)
- `offset`: integer (default: 0)
- `from_date`: ISO 8601 datetime (optional)
- `to_date`: ISO 8601 datetime (optional)

**Response:**
```json
{
  "total": 45,
  "limit": 20,
  "offset": 0,
  "syncs": [
    {
      "sync_id": "sync_calendar_20260327_060000",
      "service_type": "apple_calendar",
      "started_at": "2026-03-27T06:00:00Z",
      "completed_at": "2026-03-27T06:00:15Z",
      "duration_seconds": 15,
      "status": "success",
      "result": {
        "events_fetched": 12,
        "events_imported": 3,
        "events_pushed": 2,
        "events_updated": 1,
        "events_skipped": 6,
        "errors": []
      }
    },
    {
      "sync_id": "sync_reminders_20260327_060000",
      "service_type": "apple_reminders",
      "started_at": "2026-03-27T06:00:00Z",
      "completed_at": "2026-03-27T06:00:10Z",
      "duration_seconds": 10,
      "status": "success",
      "result": {
        "reminders_fetched": 8,
        "reminders_imported": 5,
        "reminders_skipped": 3,
        "errors": []
      }
    }
  ]
}
```

---

### 3.3 Get Sync Details

**Endpoint:** `GET /api/v1/sync/apple/history/{sync_id}`

**Response:**
```json
{
  "sync_id": "sync_calendar_20260327_060000",
  "service_type": "apple_calendar",
  "started_at": "2026-03-27T06:00:00Z",
  "completed_at": "2026-03-27T06:00:15Z",
  "duration_seconds": 15,
  "status": "success",
  "result": {
    "events_fetched": 12,
    "events_imported": 3,
    "events_pushed": 2,
    "events_updated": 1,
    "events_skipped": 6,
    "errors": []
  },
  "details": {
    "imported_events": [
      {
        "external_id": "apple_evt_123",
        "title": "Team Meeting",
        "start_time": "2026-03-27T10:00:00Z",
        "end_time": "2026-03-27T11:00:00Z",
        "slot_id": "slot_abc123"
      }
    ],
    "pushed_events": [
      {
        "slot_id": "slot_def456",
        "title": "Deep Work",
        "start_time": "2026-03-27T14:00:00Z",
        "end_time": "2026-03-27T16:00:00Z",
        "external_id": "apple_evt_456"
      }
    ],
    "errors": []
  }
}
```

---

## 4. Entity Sync Metadata API

### 4.1 Get Slot Sync Status

**Endpoint:** `GET /api/v1/calendar/slots/{slot_id}/sync`

**Response:**
```json
{
  "slot_id": "slot_abc123",
  "external_id": "apple_evt_123",
  "sync_status": "synced",
  "sync_direction": "bidirectional",
  "last_sync_at": "2026-03-27T06:00:00Z",
  "sync_error": null,
  "sync_context": {
    "source": "apple_calendar",
    "imported_at": "2026-03-27T06:00:00Z",
    "last_updated_at": "2026-03-27T06:00:00Z"
  }
}
```

**Response (Failed Sync):**
```json
{
  "slot_id": "slot_abc123",
  "external_id": "apple_evt_123",
  "sync_status": "failed",
  "sync_direction": "bidirectional",
  "last_sync_at": "2026-03-27T06:00:00Z",
  "sync_error": "Network timeout while updating event",
  "sync_context": {
    "source": "apple_calendar",
    "imported_at": "2026-03-27T06:00:00Z",
    "last_updated_at": "2026-03-27T06:00:00Z",
    "retry_count": 3
  }
}
```

---

### 4.2 Retry Failed Slot Sync

**Endpoint:** `POST /api/v1/calendar/slots/{slot_id}/sync/retry`

**Response:**
```json
{
  "success": true,
  "message": "Sync retry initiated for slot",
  "sync_status": "pending"
}
```

---

### 4.3 Get Inbox Item Sync Status

**Endpoint:** `GET /api/v1/inbox/{item_id}/sync`

**Response:**
```json
{
  "item_id": "inbox_abc123",
  "external_id": "apple_reminder_123",
  "sync_status": "synced",
  "sync_direction": "from_external",
  "last_sync_at": "2026-03-27T06:00:00Z",
  "sync_error": null,
  "sync_context": {
    "source": "apple_reminders",
    "imported_at": "2026-03-27T06:00:00Z",
    "reminders_list": "Inbox"
  }
}
```

---

## 5. Sync Statistics API

### 5.1 Get Sync Statistics

**Endpoint:** `GET /api/v1/sync/apple/stats`

**Query Parameters:**
- `service_type`: `apple_calendar` | `apple_reminders` | `all` (default: `all`)
- `period_days`: integer (default: 7, max: 90)

**Response:**
```json
{
  "period_days": 7,
  "calendar": {
    "total_syncs": 7,
    "successful_syncs": 7,
    "failed_syncs": 0,
    "success_rate": 100.0,
    "avg_duration_seconds": 12.5,
    "total_events_fetched": 84,
    "total_events_imported": 21,
    "total_events_pushed": 14,
    "total_events_updated": 7
  },
  "reminders": {
    "total_syncs": 7,
    "successful_syncs": 7,
    "failed_syncs": 0,
    "success_rate": 100.0,
    "avg_duration_seconds": 8.2,
    "total_reminders_fetched": 56,
    "total_reminders_imported": 35
  }
}
```

---

## 6. Error Response Format

All error responses follow this format:

```json
{
  "success": false,
  "error": {
    "code": "error_code",
    "message": "Human-readable error message",
    "details": "Additional error details (optional)",
    "timestamp": "2026-03-27T00:00:00Z",
    "correlation_id": "uuid-for-error-tracking"
  }
}
```

### Error Codes

| Code | Description |
|------|-------------|
| `auth_failed` | Authentication with Apple services failed |
| `network_error` | Network connectivity issue |
| `sync_failed` | General sync operation failure |
| `validation_error` | Request validation failed |
| `not_configured` | Sync not configured for this service |
| `service_unavailable` | Apple service temporarily unavailable |
| `rate_limited` | Rate limit exceeded |
| `invalid_credentials` | Invalid username or password |
| `calendar_not_found` | Specified calendar not found |
| `reminders_list_not_found` | Specified reminders list not found |

---

## 7. Webhook/Notification Contracts (Future)

### 7.1 Sync Completion Notification

**Event:** `sync.completed`

**Payload:**
```json
{
  "event": "sync.completed",
  "timestamp": "2026-03-27T06:00:15Z",
  "data": {
    "sync_id": "sync_calendar_20260327_060000",
    "service_type": "apple_calendar",
    "status": "success",
    "duration_seconds": 15,
    "summary": {
      "events_imported": 3,
      "events_pushed": 2
    }
  }
}
```

### 7.2 Sync Failure Notification

**Event:** `sync.failed`

**Payload:**
```json
{
  "event": "sync.failed",
  "timestamp": "2026-03-27T06:00:15Z",
  "data": {
    "sync_id": "sync_calendar_20260327_060000",
    "service_type": "apple_calendar",
    "status": "failed",
    "error": {
      "code": "auth_failed",
      "message": "Authentication failed"
    }
  }
}
```

---

**End of API Contracts Document**
