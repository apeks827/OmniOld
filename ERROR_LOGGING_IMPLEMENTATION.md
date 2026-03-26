# Enhanced Error Logging Implementation

## Summary

Enhanced error logging for both backend (Python/FastAPI) and frontend (Vue/TypeScript) with structured logging, correlation IDs, exception chaining, and safe error handling.

## Backend Changes

### 1. Enhanced `opti/core/logging.py`

**Added:**
- `StructuredFormatter`: Custom log formatter that enriches logs with structured context
- `correlation_id_var`: Context variable for request-scoped correlation IDs
- `set_correlation_id()`: Set/generate correlation ID for current async context
- `clear_correlation_id()`: Clear correlation ID after request
- `get_correlation_id()`: Retrieve current correlation ID
- `log_exception()`: Log exceptions with full traceback, context, and exception chain

**Features:**
- Structured context appears in log output as JSON
- Exception chains are captured and logged (e.g., `ValueError -> RuntimeError`)
- Correlation IDs flow through entire request lifecycle
- Log format: `timestamp - correlation_id - logger - level - message | context={...} | exception_chain=[...]`

### 2. Enhanced `opti/app.py`

**Added:**
- `CorrelationIdMiddleware`: Attaches correlation ID to each request/response
  - Reads `X-Correlation-ID` header from request (if present)
  - Generates new UUID if not provided
  - Adds `X-Correlation-ID` to response headers
  - Stores in `request.state.correlation_id`
  - Cleans up context var after response

**Modified:**
- CORS middleware now exposes `X-Correlation-ID` header
- Middleware order: CorrelationId → CORS → Exception handlers

### 3. Enhanced `opti/api/router.py`

**Added:**
- `get_request_log_context()`: Build structured context for request-scoped logging
- `log_route_exception()`: Helper to log route exceptions with request context

**Modified:**
- `app_error_handler()`: Now logs with structured context and adds correlation ID to response
- `generic_error_handler()`: Uses `log_exception()` for full traceback + context, adds correlation ID to response
- All error responses now include `correlation_id` in `details` field

**Response format:**
```json
{
  "code": "error_code",
  "message": "Human-readable message",
  "details": {
    "correlation_id": "uuid-here",
    ...other details
  }
}
```

### 4. Updated `tests/unit/test_error_contract.py`

**Modified:**
- Tests now verify correlation ID is present in error responses
- Tests validate structured logging output

## Frontend Changes

### 1. Enhanced `opti-frontend/src/api/client.ts`

**Added:**
- `ErrorLogEntry`: Interface for tracking errors
- `errorLog`: In-memory error log (max 100 entries)
- `logError()`: Log errors with timestamp, correlation ID, and context
- `getErrorLog()`: Retrieve error log
- `clearErrorLog()`: Clear error log
- `getErrorFrequency()`: Get error count within time window

**Modified:**
- `toApiError()`: Now logs all errors with context
  - Extracts `X-Correlation-ID` from response headers
  - Logs to console with structured context
  - Tracks errors in memory for debugging

**Console output format:**
```javascript
[API Error] {
  code: "error_code",
  message: "Error message",
  details: {...},
  url: "/api/v1/endpoint",
  method: "POST",
  correlationId: "uuid-here",
  timestamp: "2026-03-26T19:45:00.000Z"
}
```

### 2. Enhanced `opti-frontend/src/main.ts`

**Added:**
- `app.config.errorHandler`: Global Vue error handler
  - Catches unhandled component errors
  - Logs with component name, stack trace, and timestamp
  - Structured console output

- `app.config.warnHandler`: Global Vue warning handler (dev only)
  - Logs warnings with component context

- `window.addEventListener('unhandledrejection')`: Global promise rejection handler
  - Catches unhandled promise rejections
  - Logs with reason, stack trace, and timestamp
  - Prevents default browser error logging

**Console output format:**
```javascript
[Vue Error Handler] {
  error: Error,
  errorMessage: "Error message",
  errorStack: "stack trace...",
  component: "ComponentName",
  info: "lifecycle hook",
  timestamp: "2026-03-26T19:45:00.000Z"
}
```

## Testing

### Validation Script: `test_error_logging.py`

Tests:
1. Correlation ID generation and retrieval
2. Structured logging with context
3. Exception chain capture
4. API error simulation with AppError

All tests pass ✓

### Unit Tests: `tests/unit/test_error_contract.py`

Tests:
1. AppError returns flat error contract with correlation ID
2. Generic exceptions return 500 with correlation ID

All tests pass ✓

## How to Test Error Logging

### Backend

1. **Trigger an API error:**
   ```bash
   curl -v http://localhost:8000/api/v1/tasks/nonexistent-id
   ```
   - Check response headers for `X-Correlation-ID`
   - Check server logs for structured context

2. **Trigger an unexpected error:**
   - Modify a route to raise an exception
   - Check logs for full traceback + exception chain
   - Verify correlation ID in response

3. **Test correlation ID flow:**
   ```bash
   curl -H "X-Correlation-ID: test-123" http://localhost:8000/api/v1/tasks
   ```
   - Verify `test-123` appears in logs and response

### Frontend

1. **Trigger an API error:**
   - Open browser console
   - Perform an action that fails (e.g., delete nonexistent item)
   - Check console for `[API Error]` with correlation ID

2. **Trigger a Vue error:**
   - Introduce a component error (e.g., access undefined property)
   - Check console for `[Vue Error Handler]` with component context

3. **Trigger unhandled promise rejection:**
   - Add a failing async operation without catch
   - Check console for `[Unhandled Promise Rejection]`

4. **Check error frequency:**
   ```javascript
   // In browser console
   import { getErrorFrequency, getErrorLog } from '@/api/client'
   console.log(getErrorFrequency(60000)) // Errors in last minute
   console.log(getErrorLog()) // Full error log
   ```

## Error Patterns Now Detectable

### Backend
- Request correlation across services (via correlation ID)
- Exception chains (root cause analysis)
- Request context (path, method, query params)
- Error frequency by endpoint
- Structured error context for log aggregation

### Frontend
- API error patterns (by endpoint, status code)
- Component error hotspots
- Unhandled promise rejections
- Error frequency over time
- Correlation with backend errors (via correlation ID)

## Files Modified

**Backend:**
- `opti/core/logging.py` - Enhanced with structured logging
- `opti/app.py` - Added correlation ID middleware
- `opti/api/router.py` - Enhanced error handlers
- `tests/unit/test_error_contract.py` - Updated tests

**Frontend:**
- `opti-frontend/src/api/client.ts` - Added error tracking
- `opti-frontend/src/main.ts` - Added global error handlers

**New files:**
- `test_error_logging.py` - Validation script

## Next Steps (Optional)

1. **Backend error reporting endpoint:**
   - Add `POST /api/v1/errors/report` to receive frontend errors
   - Store in database for analysis

2. **Error aggregation:**
   - Integrate with log aggregation service (e.g., Loki, ELK)
   - Set up alerts for error spikes

3. **Error dashboard:**
   - Add UI to view error logs
   - Show error frequency charts
   - Filter by correlation ID, endpoint, time range

4. **Sentry/monitoring integration:**
   - Send errors to Sentry or similar service
   - Track error trends over time
