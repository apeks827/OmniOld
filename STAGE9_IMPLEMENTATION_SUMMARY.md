# Stage 9: Visibility & Observability - Implementation Summary

**Date:** 2026-03-26  
**Status:** Implemented (not committed)

## What Was Implemented

### Backend Changes

#### 1. Enhanced Repository (`opti/domains/orchestration/repository.py`)
- **`list_runs()` method enhanced** with:
  - `from_date` parameter for date range filtering
  - `to_date` parameter for date range filtering
  - Date filtering via SQL WHERE clauses
  
- **New `get_run_stats()` method** that returns:
  - Total runs, successful runs, failed runs
  - Average duration in seconds
  - Success rate percentage
  - Failure reasons breakdown (error codes with counts)
  - Aggregates data over configurable time period (default 7 days)

#### 2. Enhanced Service (`opti/domains/orchestration/service.py`)
- **New `retry_failed_run()` method** that:
  - Validates run exists and is in failed/cancelled state
  - Extracts metadata from original run
  - Adds retry metadata (`trigger_source: "manual_retry"`, `original_run_id`, `retry_timestamp`)
  - Creates new run for same scope via `execute_pipeline()`
  - Returns new orchestration run

#### 3. Enhanced Presenters (`opti/domains/orchestration/presenters.py`)
- **Extended `OrchestrationRunSummary` model** with:
  - `step_count`: Number of steps in run
  - `success_rate`: Percentage of completed steps
  - `is_manual_retry`: Boolean flag for manual retries
  - `trigger_source`: Source of run trigger (systemd, manual_retry, api, cli)
  - `error_summary`: Short error message for failed runs

- **New `OrchestrationRunStatsResponse` model** for stats endpoint

- **New helper functions**:
  - `_is_manual_retry()`: Detects manual retry from metadata
  - `_error_summary()`: Extracts error summary from failure
  - `present_run_stats()`: Presents aggregated statistics

- **Updated `present_run_list()`** to accept date filters

#### 4. Enhanced API (`opti/api/v1/orchestration.py`)
- **Enhanced `GET /api/v1/orchestration/runs`** with:
  - `start_date` query parameter (YYYY-MM-DD format)
  - `end_date` query parameter (YYYY-MM-DD format)
  - Passes filters to presenter

- **New `GET /api/v1/orchestration/runs/stats`** endpoint:
  - `days_back` query parameter (1-90, default 7)
  - Returns aggregated statistics
  - Response: `OrchestrationRunStatsResponse`

- **New `POST /api/v1/orchestration/runs/{run_id}/retry`** endpoint:
  - Accepts `RetryRunRequest` body (optional `force` flag)
  - Returns `RetryRunResponse` with new run ID
  - Error handling:
    - 404: Run not found
    - 400: Run cannot be retried (invalid state)
    - 409: Another run already in progress for scope
    - 500: Other database errors

#### 5. Updated Dependencies (`opti/api/deps.py`)
- **Enhanced `get_orchestration_service()`** to:
  - Build default registry via `build_default_registry()`
  - Return proper `OrchestrationService` instance (not just repository)
  - Required for retry functionality

### Frontend Changes

#### 1. Enhanced Types (`opti-frontend/src/types/orchestration.ts`)
- **Extended `OrchestrationRunSummary`** with:
  - `step_count: number`
  - `success_rate: number`
  - `is_manual_retry: boolean`
  - `trigger_source: string`
  - `error_summary: string | null`

- **New `OrchestrationRunStatsResponse` interface**:
  - `period_days`, `total_runs`, `successful_runs`, `failed_runs`
  - `avg_duration_seconds`, `success_rate_percent`
  - `failure_reasons: Record<string, number>`

#### 2. Enhanced API Client (`opti-frontend/src/api/orchestration.ts`)
- **Enhanced `getRuns()`** with:
  - `start_date` parameter
  - `end_date` parameter

- **New `getStats()` method**:
  - Accepts `days_back` parameter
  - Returns `OrchestrationRunStatsResponse`

- **New `retryRun()` method**:
  - Accepts `runId` parameter
  - POSTs to retry endpoint
  - Returns retry response

#### 3. Enhanced Store (`opti-frontend/src/stores/orchestration.ts`)
- **New state**:
  - `loadingStats: boolean`
  - `retryingRunId: string | null`
  - `stats: OrchestrationRunStatsResponse | null`
  - `statusFilter: string`
  - `startDate: string`
  - `endDate: string`

- **New computed properties**:
  - `currentPage`: Current page number
  - `totalPages`: Total number of pages

- **New methods**:
  - `fetchStats(daysBack)`: Fetch aggregated statistics
  - `retryRun(runId)`: Retry a failed run
  - `applyFilters()`: Apply current filters and reset to page 1
  - `goToPage(page)`: Navigate to specific page
  - `nextPage()`: Navigate to next page
  - `previousPage()`: Navigate to previous page

- **Enhanced `fetchRuns()`** to accept and persist:
  - `start_date`, `end_date` parameters
  - Updates store state with filter values

- **Enhanced `refreshAll()`** to:
  - Fetch stats alongside status and runs
  - Preserve current filters when refreshing

#### 4. Enhanced Component (`opti-frontend/src/features/orchestration/OrchestrationSection.vue`)
- **New UI sections**:
  - **Stats Panel**: Shows total runs, successful runs, failed runs, success rate, average duration
  - **Filters Panel**: Date range picker, status dropdown, apply button
  - **Pagination Controls**: Previous/Next buttons, page indicator
  - **Retry Buttons**: Per-run retry button for failed runs
  - **Enhanced Run Display**: Shows manual retry badge, error summary, success rate

- **New methods**:
  - `handleApplyFilters()`: Apply filters
  - `handleRetry(runId)`: Retry failed run

- **Enhanced run display**:
  - Shows `is_manual_retry` badge
  - Shows `error_summary` for failed runs
  - Shows `success_rate` percentage
  - Shows `trigger_source`

## Files Changed

### Backend
1. `opti/domains/orchestration/repository.py` - Enhanced list_runs, added get_run_stats
2. `opti/domains/orchestration/service.py` - Added retry_failed_run
3. `opti/domains/orchestration/presenters.py` - Extended models, added present_run_stats
4. `opti/api/v1/orchestration.py` - Added stats and retry endpoints, enhanced runs endpoint
5. `opti/api/deps.py` - Fixed get_orchestration_service to return service not repository

### Frontend
6. `opti-frontend/src/types/orchestration.ts` - Extended types
7. `opti-frontend/src/api/orchestration.ts` - Added stats and retry methods
8. `opti-frontend/src/stores/orchestration.ts` - Added stats, retry, filtering, pagination
9. `opti-frontend/src/features/orchestration/OrchestrationSection.vue` - Complete UI overhaul

## How to Test Manually

### Backend Testing

1. **Test date filtering**:
```bash
curl "http://localhost:8000/api/v1/orchestration/runs?start_date=2026-03-20&end_date=2026-03-26"
```

2. **Test status filtering**:
```bash
curl "http://localhost:8000/api/v1/orchestration/runs?status=failed"
```

3. **Test pagination**:
```bash
curl "http://localhost:8000/api/v1/orchestration/runs?limit=5&offset=0"
curl "http://localhost:8000/api/v1/orchestration/runs?limit=5&offset=5"
```

4. **Test stats endpoint**:
```bash
curl "http://localhost:8000/api/v1/orchestration/runs/stats?days_back=7"
```

5. **Test retry endpoint**:
```bash
# Get a failed run ID first
curl "http://localhost:8000/api/v1/orchestration/runs?status=failed" | jq '.runs[0].run_id'

# Retry it
curl -X POST "http://localhost:8000/api/v1/orchestration/runs/{run_id}/retry" \
  -H "Content-Type: application/json" \
  -d '{}'
```

### Frontend Testing

1. **Start the frontend dev server**:
```bash
cd opti-frontend
npm run dev
```

2. **Navigate to Settings > Orchestration section**

3. **Test stats panel**:
   - Verify stats panel shows correct aggregated data
   - Check total runs, success rate, failed runs, average duration

4. **Test filters**:
   - Select date range and apply
   - Select status filter and apply
   - Verify runs list updates correctly

5. **Test pagination**:
   - Click Next/Previous buttons
   - Verify page indicator updates
   - Verify runs list updates

6. **Test retry**:
   - Find a failed run in the list
   - Click "Retry" button
   - Verify new run is created
   - Verify UI refreshes and shows new run

7. **Test enhanced run display**:
   - Verify manual retry badge appears for retried runs
   - Verify error summary shows for failed runs
   - Verify success rate displays correctly
   - Verify trigger source is shown

### Integration Testing

Run existing integration tests to ensure no regressions:
```bash
cd /home/claw/.openclaw/workspace/opti
uv run pytest tests/integration/test_orchestration_api.py -v
```

## Known Limitations

1. **No translation strings added**: The new UI labels are hardcoded in English. Need to add to `en.ts` and `ru.ts` language files.

2. **No integration tests for new endpoints**: The new `/stats` and `/retry` endpoints don't have integration test coverage yet.

3. **Retry validation is basic**: The retry endpoint validates state but doesn't check for scope lock conflicts in detail.

4. **Stats query performance**: The stats query joins multiple tables and could be slow with large datasets. Consider adding indexes or caching if needed.

5. **No real-time updates**: The UI doesn't auto-refresh. User must manually click refresh button.

## Next Steps

1. Add translation strings to language files
2. Add integration tests for new endpoints
3. Test with real orchestration runs
4. Consider adding auto-refresh capability
5. Consider adding export/download functionality for run history
6. Consider adding more detailed failure analysis

## Design Document Reference

See `docs/STAGE9_OBSERVABILITY_DESIGN.md` for full design specification.
