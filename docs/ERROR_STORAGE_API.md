# Unified Error Storage API Reference

**Version:** 1.0  
**Last Updated:** 2026-03-27  
**Status:** Complete and QA-verified

This document describes the unified error storage API endpoints for centralized error collection and analysis.

---

## Overview

The unified error storage provides a single source of truth for errors across all application layers:

- **Frontend errors** — JavaScript exceptions, API failures, UI errors
- **Backend errors** — API exceptions, database errors, validation failures
- **Orchestration errors** — pipeline step failures, execution errors

All errors are normalized into the `error_events` table with correlation ID support for cross-layer analysis.

---

## Endpoints

### POST /api/v1/errors/frontend

**Summary:** Report a single frontend error event.

**Request Body:** `FrontendErrorReport`

```typescript
{
  error_type: string,          // Error category (e.g., "TypeError", "NetworkError")
  message: string,             // Brief error message
  context?: object,            // Additional context (route, user agent, etc.)
  stack_trace?: string,        // Stack trace (optional)
  correlation_id?: string,     // Correlation ID for linking errors
  user_id?: string,            // User identifier (optional)
  session_id?: string,         // Session identifier (optional)
  level?: "ERROR" | "CRITICAL" | "WARNING",  // Severity level (default: "ERROR")
  timestamp?: string          // ISO 8601 timestamp (optional, server sets if missing)
}
```

**Response:** `ErrorEventResponse`

```typescript
{
  id: string,
  timestamp: string,           // ISO 8601
  level: "ERROR" | "CRITICAL" | "WARNING",
  source: "frontend" | "backend" | "orchestration",
  error_type: string,
  message: string,
  context: object | null,
  stack_trace: string | null,
  correlation_id: string | null,
  user_id: string | null,
  session_id: string | null,
  created_at: string           // ISO 8601
}
```

**Example Request:**

```bash
curl -X POST "http://localhost:8000/api/v1/errors/frontend" \
  -H "Content-Type: application/json" \
  -d '{
    "error_type": "TypeError",
    "message": "Cannot read property \'length\' of undefined",
    "context": {
      "route": "/dashboard",
      "user_agent": "Mozilla/5.0...",
      "recent_actions": ["click_button", "fetch_data"]
    },
    "stack_trace": "TypeError: Cannot read property...",
    "correlation_id": "abc123-def456-ghi789",
    "level": "ERROR"
  }'
```

**Example Response:**

```json
{
  "id": "05e7c36f-77b9-4aba-b1f1-b92e1eb2d9cc",
  "timestamp": "2026-03-27T00:02:51.418971",
  "level": "ERROR",
  "source": "frontend",
  "error_type": "TypeError",
  "message": "Cannot read property 'length' of undefined",
  "context": {
    "route": "/dashboard",
    "user_agent": "Mozilla/5.0...",
    "recent_actions": ["click_button", "fetch_data"]
  },
  "stack_trace": "TypeError: Cannot read property...",
  "correlation_id": "abc123-def456-ghi789",
  "user_id": null,
  "session_id": null,
  "created_at": "2026-03-27T00:02:51.418971"
}
```

---

### POST /api/v1/errors/frontend/bulk

**Summary:** Report multiple frontend error events in a single request.

**Request Body:** `BulkFrontendErrorReport`

```typescript
{
  errors: FrontendErrorReport[]
}
```

**Response:** `ErrorEventResponse[]`

**Example Request:**

```bash
curl -X POST "http://localhost:8000/api/v1/errors/frontend/bulk" \
  -H "Content-Type: application/json" \
  -d '{
    "errors": [
      {
        "error_type": "TypeError",
        "message": "First error message",
        "context": {"route": "/page1"},
        "correlation_id": "batch-correlation-1"
      },
      {
        "error_type": "NetworkError", 
        "message": "Second error message",
        "context": {"route": "/page2"},
        "correlation_id": "batch-correlation-1"
      }
    ]
  }'
```

**Example Response:**

```json
[
  {
    "id": "error1-id",
    "timestamp": "2026-03-27T00:03:01.123456",
    "level": "ERROR",
    "...": "..."
  },
  {
    "id": "error2-id", 
    "timestamp": "2026-03-27T00:03:01.123457",
    "level": "ERROR",
    "...": "..."
  }
]
```

---

### GET /api/v1/errors

**Summary:** List error events with optional filtering.

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `level` | string | No | null | Filter by severity: `ERROR`, `CRITICAL`, `WARNING` |
| `source` | string | No | null | Filter by source: `frontend`, `backend`, `orchestration` |
| `correlation_id` | string | No | null | Filter by correlation ID |
| `error_type` | string | No | null | Filter by error type |
| `limit` | integer | No | 100 | Page size (1-1000) |
| `offset` | integer | No | 0 | Page offset (0-based) |

**Response:** `ErrorEventListResponse`

```typescript
{
  events: ErrorEventResponse[],
  total: number,
  limit: number,
  offset: number
}
```

**Example Request:**

```bash
curl "http://localhost:8000/api/v1/errors?source=backend&level=ERROR&limit=50"
```

**Example Response:**

```json
{
  "events": [
    {
      "id": "05e7c36f-77b9-4aba-b1f1-b92e1eb2d9cc",
      "timestamp": "2026-03-27T00:02:51.418971",
      "level": "WARNING",
      "source": "backend",
      "error_type": "not_found",
      "message": "Task not found",
      "context": {
        "path": "/api/v1/tasks/nonexistent-id",
        "method": "GET",
        "query_params": {"id": "nonexistent-id"}
      },
      "stack_trace": null,
      "correlation_id": "b1f42626-7a87-44d4-8fc6-4c70b97374de",
      "user_id": null,
      "session_id": null,
      "created_at": "2026-03-27T00:02:51.418971"
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0
}
```

---

### GET /api/v1/errors/stats

**Summary:** Get aggregated error statistics.

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `hours` | integer | No | 24 | Time window in hours to aggregate (1-168) |

**Response:** `ErrorStatsResponse`

```typescript
{
  total_count: number,
  recent_count: number,
  by_level: Record<string, number>,
  by_source: Record<string, number>, 
  by_error_type: Record<string, number>
}
```

**Example Request:**

```bash
curl "http://localhost:8000/api/v1/errors/stats?hours=24"
```

**Example Response:**

```json
{
  "total_count": 25,
  "recent_count": 12,
  "by_level": {
    "ERROR": 15,
    "WARNING": 8,
    "CRITICAL": 2
  },
  "by_source": {
    "frontend": 18,
    "backend": 7,
    "orchestration": 0
  },
  "by_error_type": {
    "TypeError": 8,
    "NetworkError": 5,
    "not_found": 4,
    "validation_error": 3,
    "step_execution_error": 2,
    "ConnectionError": 3
  }
}
```

---

### GET /api/v1/errors/{event_id}

**Summary:** Get a specific error event by ID.

**Path Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `event_id` | string | Yes | Error event ID |

**Response:** `ErrorEventResponse`

**Example Request:**

```bash
curl "http://localhost:8000/api/v1/errors/05e7c36f-77b9-4aba-b1f1-b92e1eb2d9cc"
```

**Example Response:**

```json
{
  "id": "05e7c36f-77b9-4aba-b1f1-b92e1eb2d9cc",
  "timestamp": "2026-03-27T00:02:51.418971",
  "level": "WARNING",
  "source": "backend",
  "error_type": "not_found",
  "message": "Task not found",
  "context": {
    "path": "/api/v1/tasks/nonexistent-id",
    "method": "GET",
    "query_params": {"id": "nonexistent-id"}
  },
  "stack_trace": null,
  "correlation_id": "b1f42626-7a87-44d4-8fc6-4c70b97374de",
  "user_id": null,
  "session_id": null,
  "created_at": "2026-03-27T00:02:51.418971"
}
```

---

### GET /api/v1/errors/correlation/{correlation_id}

**Summary:** Get all error events with the same correlation ID.

**Path Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `correlation_id` | string | Yes | Correlation ID to search for |

**Response:** `ErrorEventListResponse`

**Example Request:**

```bash
curl "http://localhost:8000/api/v1/errors/correlation/b1f42626-7a87-44d4-8fc6-4c70b97374de"
```

**Example Response:**

```json
{
  "events": [
    {
      "id": "05e7c36f-77b9-4aba-b1f1-b92e1eb2d9cc",
      "timestamp": "2026-03-27T00:02:51.418971",
      "level": "WARNING",
      "source": "backend",
      "error_type": "not_found",
      "message": "Task not found",
      "context": {
        "path": "/api/v1/tasks/nonexistent-id",
        "method": "GET"
      },
      "stack_trace": null,
      "correlation_id": "b1f42626-7a87-44d4-8fc6-4c70b97374de",
      "...": "..."
    },
    {
      "id": "another-event-id",
      "timestamp": "2026-03-27T00:02:52.123456",
      "level": "ERROR",
      "source": "frontend",
      "error_type": "NetworkError",
      "message": "API request failed",
      "context": {
        "route": "/dashboard",
        "api_endpoint": "/api/v1/tasks/nonexistent-id"
      },
      "stack_trace": null,
      "correlation_id": "b1f42626-7a87-44d4-8fc6-4c70b97374de",
      "...": "..."
    }
  ],
  "total": 2,
  "limit": 2,
  "offset": 0
}
```

---

## Error Event Model

All error events are stored with consistent structure:

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Unique error event ID (UUID) |
| `timestamp` | datetime | When error occurred |
| `level` | enum | Severity: `ERROR`, `CRITICAL`, `WARNING` |
| `source` | enum | Source: `frontend`, `backend`, `orchestration` |
| `error_type` | string | Error category (e.g., "TypeError", "not_found") |
| `message` | string | Brief error description |
| `context` | JSON | Additional context (structured data) |
| `stack_trace` | text | Full stack trace (if available) |
| `correlation_id` | string | Cross-layer correlation ID |
| `user_id` | string | Associated user ID |
| `session_id` | string | Associated session ID |
| `created_at` | datetime | When event was stored |

---

## Correlation ID Flow

Correlation IDs enable cross-layer error analysis:

1. **Request Initiation:** Frontend generates correlation ID for API requests
2. **Request Handling:** Backend propagates correlation ID via headers
3. **Error Occurrence:** All related errors include the same correlation ID
4. **Analysis:** Use `/api/v1/errors/correlation/{id}` to see complete error chain

### Header Propagation

Frontend API client automatically includes correlation ID:

```
X-Correlation-ID: abc123-def456-ghi789
```

Backend echoes correlation ID in responses:

```
X-Correlation-ID: abc123-def456-ghi789
```

### Frontend Correlation

When frontend detects API error, it uses the correlation ID from response headers:

```typescript
// In errorReporter.ts
const correlationId = response.headers.get('X-Correlation-ID');
errorReporter.reportApiError(error, correlationId);
```

---

## Frontend Integration

### Error Reporter Service

The frontend includes a singleton error reporter:

```typescript
// In src/services/errorReporter.ts
class ErrorReporter {
  static instance: ErrorReporter;
  
  report(error: Error, context?: object, correlationId?: string): void;
  reportError(error: Error, context?: object, correlationId?: string): void;
  reportVueError(error: Error, vm: any, info: string, correlationId?: string): void;
  reportApiError(error: Error, correlationId?: string): void;
  
  // Batch and send errors to backend
  private flush(): Promise<void>;
}
```

### Global Error Handlers

Error reporter is integrated into global handlers:

```typescript
// In src/main.ts
app.config.errorHandler = (err, vm, info) => {
  ErrorReporter.instance.reportVueError(err, vm, info);
};

window.addEventListener('unhandledrejection', (event) => {
  ErrorReporter.instance.reportError(event.reason);
});
```

### Automatic Context

Frontend errors include rich context:

```typescript
{
  "route": "/dashboard",
  "user_agent": "Mozilla/5.0...",
  "page_url": "http://localhost:5173/dashboard",
  "recent_actions": ["click_save", "navigate_to_dashboard"],
  "timestamp": "2026-03-27T00:05:00.123Z"
}
```

---

## Backend Integration

### Error Handlers

Backend automatically captures and persists errors:

```python
# In api/router.py
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    # Persist to error_events
    await error_event_service.capture_backend_error(...)
    
    # Return standard error response
    return JSONResponse(...)

@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    # Log and persist unexpected exceptions
    await error_event_service.capture_backend_error(...)
    
    # Return generic error response
    return JSONResponse(...)
```

### Correlation ID Middleware

Correlation IDs are managed automatically:

```python
# In app.py
@app.middleware("http")
async def attach_correlation_id(request: Request, call_next: Callable):
    correlation_id = set_correlation_id(request.headers.get("X-Correlation-ID"))
    request.state.correlation_id = correlation_id
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response
```

---

## Orchestration Integration

### Step Failure Mirroring

Orchestration step failures are mirrored to unified storage:

```python
# In domains/orchestration/service.py
async def _mark_step_failed(self, run_id: str, step_name: str, ...):
    # Mark step as failed in orchestration tables
    await self.repository.update_step(...)
    
    # Mirror to unified error storage
    if self.error_event_service:
        await self.error_event_service.capture_orchestration_error(
            error_type=error_code,
            message=error_message,
            run_id=run_id,
            step_name=step_name,
            correlation_id=run_id,  # Use run_id as correlation_id for orchestration
            ...
        )
```

### Orchestration Error Source

Orchestration errors use special source type:

```python
# In domains/error_events/models.py
class ErrorSource(str, Enum):
    BACKEND = "backend"
    FRONTEND = "frontend" 
    ORCHESTRATION = "orchestration"  # Added for orchestration errors
```

---

## Migration Schema

Database schema for error storage:

```sql
-- From db/migrations/0016_error_storage.sql and 0017_error_storage_orchestration_source.sql
CREATE TABLE error_events (
    id TEXT PRIMARY KEY,
    timestamp DATETIME NOT NULL,
    level TEXT NOT NULL CHECK(level IN ('ERROR', 'CRITICAL', 'WARNING')),
    source TEXT NOT NULL CHECK(source IN ('backend', 'frontend', 'orchestration')),
    error_type TEXT NOT NULL,
    message TEXT NOT NULL,
    context TEXT,  -- JSON
    stack_trace TEXT,
    correlation_id TEXT,
    user_id TEXT,
    session_id TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for efficient querying
CREATE INDEX idx_error_events_timestamp ON error_events(timestamp);
CREATE INDEX idx_error_events_correlation_id ON error_events(correlation_id);
CREATE INDEX idx_error_events_level ON error_events(level);
CREATE INDEX idx_error_events_source ON error_events(source);
CREATE INDEX idx_error_events_error_type ON error_events(error_type);
```

---

## Verification

All endpoints are covered by integration tests in `tests/integration/test_error_storage_api.py`:

- `test_report_frontend_error` — single error ingestion
- `test_report_frontend_errors_bulk` — bulk ingestion
- `test_list_errors_with_filters` — filtering functionality
- `test_get_error_stats` — statistics aggregation
- `test_get_specific_error` — individual error retrieval
- `test_get_correlated_errors` — correlation lookup
- `test_backend_error_persistence` — backend error capture

QA verification report: `docs/UNIFIED_ERROR_STORAGE_QA_VERIFICATION_REPORT.md`

---

## Related Documentation

- `docs/UNIFIED_ERROR_STORAGE_ARCHITECTURE.md` — architecture and correlation flow
- `docs/ERROR_STORAGE_IMPLEMENTATION.md` — implementation details
- `docs/ERROR_DETECTION_CRON.md` — automated error analysis
- `docs/STAGE9_OBSERVABILITY_API.md` — orchestration observability endpoints
- `docs/PHASE9_DAILY_ORCHESTRATION.md` — orchestration feature overview
