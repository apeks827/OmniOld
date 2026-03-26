# Unified Error Storage Implementation Summary

## What Was Implemented

### Backend Components

1. **Database Migration** (`opti/db/migrations/0016_error_storage.sql`)
   - Created `error_events` table with fields:
     - id, timestamp, level, source, correlation_id
     - error_type, message, context (JSON), stack_trace
     - user_id, session_id, created_at
   - Indexes on timestamp, correlation_id, level, source, error_type

2. **Error Events Domain** (`opti/domains/error_events/`)
   - `models.py`: ErrorEvent, ErrorLevel, ErrorSource, ErrorEventQuery, ErrorEventStats
   - `repository.py`: ErrorEventRepository with CRUD operations
   - `service.py`: ErrorEventService with 60+ helper methods for analysis
   - `schemas.py`: Pydantic schemas for API validation

3. **API Endpoints** (`opti/api/v1/errors.py`)
   - `POST /api/v1/errors/frontend` - single frontend error report
   - `POST /api/v1/errors/frontend/bulk` - batch frontend error reports
   - `GET /api/v1/errors` - list errors with filtering
   - `GET /api/v1/errors/stats` - aggregated statistics
   - `GET /api/v1/errors/{event_id}` - get specific error
   - `GET /api/v1/errors/correlation/{correlation_id}` - correlated errors

4. **Backend Error Persistence** (`opti/api/router.py`)
   - Enhanced `app_error_handler` to persist AppError to error_events
   - Enhanced `generic_error_handler` to persist unexpected exceptions
   - Both handlers preserve correlation_id flow

### Frontend Components

1. **Error Reporter Service** (`opti-frontend/src/services/errorReporter.ts`)
   - Singleton ErrorReporter class with batching (max 10 errors, 5s flush)
   - Methods: report, reportError, reportVueError, reportApiError
   - Automatic context enrichment (user_agent, route, recent_actions)
   - Offline-aware with retry logic
   - Uses fetch API directly (no circular dependency)
   - Tracks recent user actions for context

2. **Global Error Integration** (`opti-frontend/src/main.ts`)
   - Vue error handler → errorReporter.reportVueError
   - Unhandled promise rejection → errorReporter.reportError
   - App startup errors → errorReporter.reportError (CRITICAL)
   - Router navigation tracking for context

3. **API Client Integration** (`opti-frontend/src/api/client.ts`)
   - API errors automatically reported via errorReporter.reportApiError
   - Correlation ID tracking from response headers

### Testing

Created integration tests (`tests/integration/test_error_storage_api.py`):
- Frontend error report storage
- Backend AppError persistence with correlation_id
- Unexpected exception persistence
- Error stats aggregation
- Bulk frontend error reporting

## Migration File Location

`opti/db/migrations/0016_error_storage.sql`

## How to Test Error Capture

### Backend Error Capture

1. **Start the backend:**
   ```bash
   cd /home/claw/.openclaw/workspace/opti
   uvicorn opti.app:app --reload
   ```

2. **Run integration tests:**
   ```bash
   pytest tests/integration/test_error_storage_api.py -v
   ```

3. **Manual backend error test:**
   ```bash
   # Trigger an AppError
   curl -X GET http://localhost:8000/api/v1/tasks/nonexistent-id
   
   # Check error was stored
   curl -X GET http://localhost:8000/api/v1/errors?source=backend&limit=10
   ```

### Frontend Error Capture

1. **Start frontend dev server:**
   ```bash
   cd /home/claw/.openclaw/workspace/opti/opti-frontend
   npm run dev
   ```

2. **Trigger frontend errors:**
   - Open browser console
   - Navigate to http://localhost:5173
   - Errors will be automatically captured and batched
   - Check Network tab for POST to `/api/v1/errors/frontend`

3. **Manual frontend error test:**
   ```javascript
   // In browser console
   throw new Error('Test frontend error')
   
   // Or trigger via API
   fetch('http://localhost:8000/api/v1/errors/frontend', {
     method: 'POST',
     headers: { 'Content-Type': 'application/json' },
     body: JSON.stringify({
       error_type: 'ManualTest',
       message: 'Manual test error',
       level: 'ERROR',
       context: { test: true }
     })
   })
   ```

### Correlation ID Flow

1. **Make API request from frontend** (correlation_id auto-attached)
2. **Backend error occurs** → stored with correlation_id
3. **Frontend receives error** → reports to backend with same correlation_id
4. **Query correlated errors:**
   ```bash
   curl -X GET "http://localhost:8000/api/v1/errors/correlation/{correlation_id}"
   ```

## Example Queries for Error Analysis

### Recent Errors
```sql
SELECT timestamp, level, source, error_type, message, correlation_id 
FROM error_events 
ORDER BY timestamp DESC 
LIMIT 20;
```

### Errors by Correlation ID
```sql
SELECT timestamp, source, error_type, message 
FROM error_events 
WHERE correlation_id = 'your-correlation-id' 
ORDER BY timestamp ASC;
```

### Top Error Types (Last 24h)
```sql
SELECT error_type, COUNT(*) as count 
FROM error_events 
WHERE timestamp >= datetime('now', '-1 day') 
GROUP BY error_type 
ORDER BY count DESC 
LIMIT 10;
```

### Frontend vs Backend Error Count
```sql
SELECT source, COUNT(*) as count 
FROM error_events 
GROUP BY source;
```

### Errors with Context (Route Analysis)
```sql
SELECT 
  json_extract(context, '$.route') as route, 
  COUNT(*) as count 
FROM error_events 
WHERE source = 'frontend' 
GROUP BY route 
ORDER BY count DESC;
```

### Cross-Layer Correlation Analysis
```sql
SELECT 
  correlation_id, 
  COUNT(*) as event_count,
  GROUP_CONCAT(DISTINCT source) as sources,
  GROUP_CONCAT(error_type) as error_types
FROM error_events 
WHERE correlation_id IS NOT NULL
GROUP BY correlation_id
HAVING COUNT(DISTINCT source) > 1
ORDER BY event_count DESC;
```

### API Endpoint
```bash
# Get error stats
curl http://localhost:8000/api/v1/errors/stats?hours=24

# List recent errors
curl http://localhost:8000/api/v1/errors?limit=50

# Filter by source
curl http://localhost:8000/api/v1/errors?source=frontend&limit=20

# Filter by level
curl http://localhost:8000/api/v1/errors?level=CRITICAL&limit=10

# Get correlated errors
curl http://localhost:8000/api/v1/errors/correlation/{correlation_id}
```

## Known Issues

1. **Frontend i18n duplicate keys** (pre-existing, unrelated to this feature):
   - `opti-frontend/src/lang/en.ts:284` - duplicate `scope` key in orchestration
   - `opti-frontend/src/lang/ru.ts:282` - duplicate `scope` key in orchestration
   - These need manual cleanup but don't affect error storage functionality

2. **Test dependency**: `pytest-asyncio` must be installed for integration tests

## Next Steps (Not Implemented)

- Error analysis cron job for pattern detection
- Error retention policy (auto-cleanup old errors)
- Error dashboard UI component
- Error notification/alerting on critical errors
- Error deduplication logic
