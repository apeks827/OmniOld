# Unified Error Storage Architecture

**Last Updated:** 2026-03-27  
**Status:** Implemented and QA-verified

This document describes the architecture for unified error storage across frontend, backend, and orchestration layers.

---

## 1. Purpose

The unified error storage system provides a single normalized source for error events across all application layers:

- **Frontend errors:** JavaScript exceptions, unhandled rejections, API failures, UI errors
- **Backend errors:** API exceptions, database errors, validation failures, unexpected exceptions
- **Orchestration errors:** pipeline step failures, execution errors, dependency failures

This enables:
- cross-layer error correlation via correlation IDs;
- centralized error analysis and pattern detection;
- operational visibility into system health;
- automated error reporting and alerting.

---

## 2. Architectural Position

```text
Frontend                Backend                 Orchestration
   |                       |                          |
   | JS errors            | AppError                 | Step failures
   | API failures         | Exceptions               | Execution errors
   |                       |                          |
   v                       v                          v
ErrorReporter    →   error_events table   ←   OrchestrationService
   |                       |                          |
   | POST /errors/frontend | error handlers           | _mark_step_failed
   |                       |                          |
   +-----------------------------------------------------------+
                            |
                            v
                    ErrorEventService
                            |
                            v
                    ErrorEventRepository
                            |
                            v
                    error_events table (SQLite)
                            |
                            v
                    Error analysis / reporting
```

---

## 3. Core Components

### 3.1 Database Schema

**Table:** `error_events`

```sql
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

**Migrations:**
- `0016_error_storage.sql` — initial schema
- `0017_error_storage_orchestration_source.sql` — added orchestration source

### 3.2 Domain Models

**File:** `opti/domains/error_events/models.py`

```python
class ErrorLevel(str, Enum):
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"
    WARNING = "WARNING"

class ErrorSource(str, Enum):
    BACKEND = "backend"
    FRONTEND = "frontend"
    ORCHESTRATION = "orchestration"

@dataclass
class ErrorEvent:
    id: str
    timestamp: datetime
    level: ErrorLevel
    source: ErrorSource
    error_type: str
    message: str
    context: Optional[dict[str, Any]] = None
    stack_trace: Optional[str] = None
    correlation_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    created_at: Optional[datetime] = None
```

### 3.3 Repository Layer

**File:** `opti/domains/error_events/repository.py`

Responsibilities:
- persist error events to SQLite;
- query error events with filtering;
- count error events for pagination;
- retrieve specific error events by ID.

Key methods:
- `create_error_event(...)`
- `list_error_events(query: ErrorEventQuery)`
- `count_error_events(query: ErrorEventQuery)`
- `get_error_event_by_id(event_id: str)`

### 3.4 Service Layer

**File:** `opti/domains/error_events/service.py`

Responsibilities:
- capture frontend errors via API;
- capture backend errors via exception handlers;
- capture orchestration errors via service integration;
- provide error analysis helpers (60+ methods);
- aggregate error statistics;
- find correlated errors by correlation ID.

Key methods:
- `capture_frontend_error(...)`
- `capture_backend_error(...)`
- `capture_orchestration_error(...)`
- `find_correlated_errors(correlation_id: str)`
- `get_error_stats(hours: int)`
- `list_error_events(query: ErrorEventQuery)`

### 3.5 API Layer

**File:** `opti/api/v1/errors.py`

Responsibilities:
- expose frontend error ingestion endpoints;
- expose error listing and filtering;
- expose error statistics;
- expose correlation lookup.

Key endpoints:
- `POST /api/v1/errors/frontend`
- `POST /api/v1/errors/frontend/bulk`
- `GET /api/v1/errors`
- `GET /api/v1/errors/stats`
- `GET /api/v1/errors/{event_id}`
- `GET /api/v1/errors/correlation/{correlation_id}`

---

## 4. Error Ingestion Flows

### 4.1 Frontend Error Flow

```text
JavaScript error occurs
    -> ErrorReporter.reportError(error, context, correlationId)
    -> ErrorReporter batches error (max 10, flush after 5s)
    -> ErrorReporter.flush()
    -> POST /api/v1/errors/frontend/bulk
    -> ErrorEventService.capture_frontend_error(...)
    -> ErrorEventRepository.create_error_event(...)
    -> error_events table
```

**Context enrichment:**
- `route`: current Vue Router route
- `user_agent`: browser user agent
- `page_url`: current page URL
- `recent_actions`: last N user actions tracked by router
- `timestamp`: client-side timestamp

**Batching behavior:**
- errors are batched up to 10 events;
- batch is flushed after 5 seconds of inactivity;
- batch is flushed immediately on page unload;
- offline errors are queued and sent when connection restored.

### 4.2 Backend Error Flow

```text
Exception occurs in API handler
    -> app_error_handler(request, exc) or generic_error_handler(request, exc)
    -> ErrorEventService.capture_backend_error(...)
    -> ErrorEventRepository.create_error_event(...)
    -> error_events table
    -> return error response to client
```

**Context enrichment:**
- `path`: request path
- `method`: HTTP method
- `query_params`: query parameters
- `correlation_id`: from request headers or generated
- `stack_trace`: full Python traceback (for unexpected exceptions)

**Error types:**
- `AppError` → structured error with code/message/details
- `Exception` → unexpected exception with full traceback

### 4.3 Orchestration Error Flow

```text
Orchestration step fails
    -> OrchestrationService._mark_step_failed(...)
    -> update orchestration_step_attempts with failure
    -> ErrorEventService.capture_orchestration_error(...)
    -> ErrorEventRepository.create_error_event(...)
    -> error_events table
```

**Context enrichment:**
- `run_id`: orchestration run ID
- `step_name`: failed step name
- `attempt_number`: attempt number
- `scope_key`: orchestration scope
- `correlation_id`: run_id (for orchestration errors)

**Integration point:**
- `OrchestrationService.__init__` accepts optional `error_event_service`
- `_mark_step_failed` calls `error_event_service.capture_orchestration_error` if available
- failure is logged as warning if error storage fails (non-blocking)

---

## 5. Correlation ID Flow

Correlation IDs enable cross-layer error analysis.

### 5.1 Request-Level Correlation

```text
Frontend initiates API request
    -> generate correlation ID (UUID)
    -> include in request header: X-Correlation-ID
    -> backend receives request
    -> middleware extracts correlation ID
    -> set_correlation_id(correlation_id)
    -> store in request.state.correlation_id
    -> backend processes request
    -> error occurs (backend or frontend-side)
    -> both errors include same correlation_id
    -> backend returns response with X-Correlation-ID header
    -> frontend extracts correlation ID from response
    -> frontend error reporter uses correlation ID
```

### 5.2 Correlation ID Propagation

**Middleware:** `opti/app.py`

```python
@app.middleware("http")
async def attach_correlation_id(request: Request, call_next: Callable):
    correlation_id = set_correlation_id(request.headers.get("X-Correlation-ID"))
    request.state.correlation_id = correlation_id
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response
```

**Context variable:** `opti/core/logging.py`

```python
correlation_id_var: ContextVar[str | None] = ContextVar("correlation_id", default=None)

def set_correlation_id(correlation_id: str | None = None) -> str:
    resolved_id = correlation_id or str(uuid.uuid4())
    correlation_id_var.set(resolved_id)
    return resolved_id

def get_correlation_id() -> str | None:
    return correlation_id_var.get()
```

### 5.3 Orchestration Correlation

For orchestration errors:
- `correlation_id = run_id`
- this allows linking all step failures within a single orchestration run
- cross-layer correlation works if orchestration was triggered by an API request with correlation ID

---

## 6. Error Analysis Capabilities

### 6.1 Error Statistics

```python
stats = await error_event_service.get_error_stats(hours=24)
```

Returns:
- total error count
- recent error count (within time window)
- breakdown by level (ERROR, CRITICAL, WARNING)
- breakdown by source (frontend, backend, orchestration)
- breakdown by error type

### 6.2 Correlation Lookup

```python
events = await error_event_service.find_correlated_errors(correlation_id)
```

Returns all error events with the same correlation ID, ordered by timestamp.

Use cases:
- trace frontend API error back to backend exception
- see complete error chain for a failed request
- identify cascading failures

### 6.3 Cross-Layer Correlation Analysis

```python
correlations = await error_event_service.get_frontend_backend_correlations(limit=100)
```

Returns correlation IDs that have errors from multiple sources (frontend + backend).

Use cases:
- identify API failures that affected both layers
- measure correlation coverage
- detect missing correlation IDs

### 6.4 Error Pattern Detection

Service provides 60+ helper methods for error analysis:
- `get_recent_errors_by_type(error_type, hours)`
- `get_error_frequency_by_hour(hours)`
- `get_top_error_types(limit)`
- `get_errors_by_source(source, hours)`
- `get_correlation_timeline(correlation_id)`
- `get_distinct_correlation_ids(hours)`
- `count_correlated_errors(correlation_id)`
- etc.

---

## 7. Frontend Integration

### 7.1 Error Reporter Service

**File:** `opti-frontend/src/services/errorReporter.ts`

```typescript
class ErrorReporter {
  private static instance: ErrorReporter;
  private errorQueue: FrontendErrorReport[] = [];
  private flushTimer: number | null = null;
  private recentActions: string[] = [];
  
  static getInstance(): ErrorReporter;
  
  report(error: Error, context?: object, correlationId?: string): void;
  reportError(error: Error, context?: object, correlationId?: string): void;
  reportVueError(error: Error, vm: any, info: string, correlationId?: string): void;
  reportApiError(error: Error, correlationId?: string): void;
  
  trackAction(action: string): void;
  private flush(): Promise<void>;
}
```

**Features:**
- singleton pattern for global access
- automatic batching (max 10 errors, 5s flush interval)
- context enrichment (route, user agent, recent actions)
- offline-aware (queues errors when offline)
- correlation ID extraction from API responses

### 7.2 Global Error Handlers

**File:** `opti-frontend/src/main.ts`

```typescript
// Vue error handler
app.config.errorHandler = (err, vm, info) => {
  ErrorReporter.instance.reportVueError(err, vm, info);
};

// Unhandled promise rejection handler
window.addEventListener('unhandledrejection', (event) => {
  ErrorReporter.instance.reportError(event.reason, {
    type: 'unhandled_rejection',
  });
});

// Router navigation tracking
router.afterEach((to) => {
  ErrorReporter.instance.trackAction(`navigate_to_${to.name || to.path}`);
});
```

### 7.3 API Client Integration

**File:** `opti-frontend/src/api/client.ts`

```typescript
// API errors automatically reported
catch (error) {
  const correlationId = response?.headers?.get('X-Correlation-ID');
  ErrorReporter.instance.reportApiError(error, correlationId);
  throw error;
}
```

---

## 8. Backend Integration

### 8.1 Error Handlers

**File:** `opti/api/router.py`

```python
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    correlation_id = getattr(request.state, "correlation_id", None) or get_correlation_id()
    
    # Persist to error_events
    if error_event_service:
        await error_event_service.capture_backend_error(
            error_type=exc.code,
            message=exc.message,
            context={"path": request.url.path, "method": request.method, ...},
            correlation_id=correlation_id,
            level=ErrorLevel.WARNING,
        )
    
    return JSONResponse(...)

@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    correlation_id = getattr(request.state, "correlation_id", None) or get_correlation_id()
    
    # Log and persist unexpected exceptions
    if error_event_service:
        await error_event_service.capture_backend_error(
            error_type=type(exc).__name__,
            message=str(exc),
            context={"path": request.url.path, "method": request.method, ...},
            stack_trace=traceback.format_exc(),
            correlation_id=correlation_id,
            level=ErrorLevel.ERROR,
        )
    
    return JSONResponse(...)
```

### 8.2 Dependency Injection

**File:** `opti/api/deps.py`

```python
async def get_error_event_service() -> ErrorEventService:
    db = await get_db()
    repository = ErrorEventRepository(db)
    return ErrorEventService(repository)
```

---

## 9. Orchestration Integration

### 9.1 Service Integration

**File:** `opti/domains/orchestration/service.py`

```python
class OrchestrationService:
    def __init__(
        self,
        repository: OrchestrationRepository,
        step_registry: Dict[str, StepFunction],
        error_event_service: Optional[Any] = None,
    ):
        self.repository = repository
        self.step_registry = step_registry
        self.error_event_service = error_event_service
    
    async def _mark_step_failed(
        self,
        run_id: str,
        step_name: str,
        error_code: str,
        error_message: str,
        scope_key: Optional[str] = None,
        attempt_number: Optional[int] = None,
    ):
        # Mark step as failed in orchestration tables
        await self.repository.update_step(...)
        
        # Mirror failure to unified error storage
        if self.error_event_service:
            try:
                await self.error_event_service.capture_orchestration_error(
                    error_type=error_code,
                    message=error_message,
                    run_id=run_id,
                    step_name=step_name,
                    attempt_number=attempt_number,
                    scope_key=scope_key,
                    level=ErrorLevel.ERROR,
                    correlation_id=run_id,
                )
            except Exception as err:
                logger.warning("Failed to persist orchestration error to error_events: %s", err)
```

### 9.2 Service Construction

**File:** `opti/api/deps.py`

```python
async def get_orchestration_service() -> OrchestrationService:
    db = await get_db()
    repository = OrchestrationRepository(db)
    registry = build_default_registry()
    error_event_service = await get_error_event_service()
    return OrchestrationService(repository, registry, error_event_service)
```

---

## 10. Design Constraints and Tradeoffs

### 10.1 Chosen Approach

- single normalized table for all error sources
- correlation ID as first-class linking mechanism
- source-specific context stored as JSON
- orchestration errors mirrored (not moved) from source tables

### 10.2 Benefits

- unified query surface for cross-layer analysis
- correlation ID enables request-level tracing
- minimal schema complexity
- SQLite-friendly (no external dependencies)
- non-blocking error capture (failures logged, not raised)

### 10.3 Non-Goals

- replace source-specific error tables (e.g., `orchestration_step_attempts`)
- real-time streaming error dashboards
- external observability backends (Sentry, Datadog, etc.)
- automatic error deduplication
- error retention policies (manual cleanup for now)

---

## 11. Verification Status

Unified error storage is considered complete for this commit because:

- backend error capture works (AppError and exceptions)
- frontend error capture works (API endpoint and error reporter)
- orchestration error mirroring works
- correlation ID flow works across all layers
- API endpoints are functional
- integration tests pass
- runtime verification passed (QA report)

Primary verification documents:
- `docs/UNIFIED_ERROR_STORAGE_QA_VERIFICATION_REPORT.md`
- `docs/QA_UNIFIED_ERROR_STORAGE_VERIFICATION.md`
- `docs/ERROR_STORAGE_IMPLEMENTATION.md`

---

## 12. Known Limitations

### 12.1 Orchestration Error Mirroring

Orchestration errors are mirrored to `error_events` but:
- orchestration-specific tables remain the source of truth
- `error_events` is the cross-layer observability layer
- orchestration error context is simplified (run_id, step_name, attempt_number)

### 12.2 Error Retention

No automatic retention policy implemented yet:
- errors accumulate indefinitely
- manual cleanup required for long-running systems
- future: add retention policy (e.g., delete errors older than 90 days)

### 12.3 Error Deduplication

No automatic deduplication:
- identical errors create separate events
- analysis layer can group by error_type/message
- future: add deduplication logic based on error fingerprint

---

## 13. Related Documents

- `docs/ERROR_STORAGE_API.md` — API contract reference
- `docs/ERROR_STORAGE_IMPLEMENTATION.md` — implementation details
- `docs/ERROR_DETECTION_CRON.md` — automated error analysis
- `docs/STAGE9_OBSERVABILITY_ARCHITECTURE.md` — orchestration observability
- `docs/UNIFIED_ERROR_STORAGE_QA_VERIFICATION_REPORT.md` — QA verification
- `docs/QA_UNIFIED_ERROR_STORAGE_VERIFICATION.md` — runtime verification

---

## 14. Truthful Status Statement

For this commit, the accurate framing is:

- **Unified error storage is functionally complete.**
- **Unified error storage is runtime-verified.**
- **Error correlation works across frontend, backend, and orchestration sources.**
- **Frontend error reporter batches and sends errors correctly.**
- **Backend error handlers persist errors to unified storage.**
- **Orchestration step failures are mirrored to unified storage.**
- **Correlation ID flow enables cross-layer error analysis.**
