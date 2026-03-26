# Stage 9 Observability API Reference

**Version:** 1.0  
**Last Updated:** 2026-03-27  
**Status:** Complete and QA-verified

This document describes the orchestration observability API endpoints added in Stage 9.

---

## Overview

Stage 9 adds three new orchestration endpoints for historical run visibility, aggregated statistics, and manual retry capability:

- `GET /api/v1/orchestration/runs` — enhanced with filters, pagination
- `GET /api/v1/orchestration/runs/stats` — aggregated success/failure metrics
- `POST /api/v1/orchestration/runs/{run_id}/retry` — manual retry for failed runs

All endpoints are read-only except retry, which creates a new independent run.

---

## Endpoints

### GET /api/v1/orchestration/runs

**Summary:** List recent orchestration runs with filtering and pagination.

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `limit` | integer | No | 20 | Page size (1-100) |
| `offset` | integer | No | 0 | Page offset (0-based) |
| `status` | string | No | null | Filter by status: `completed`, `failed`, `running`, `pending`, `cancelled` |
| `start_date` | string | No | null | Filter by start date (YYYY-MM-DD format) |
| `end_date` | string | No | null | Filter by end date (YYYY-MM-DD format) |

**Response:** `OrchestrationRunListResponse`

```typescript
{
  runs: OrchestrationRunSummary[],
  total: number,
  limit: number,
  offset: number
}
```

**OrchestrationRunSummary:**

```typescript
{
  run_id: string,
  scope_key: string,
  scope_date: string | null,
  status: string,
  started_at: string,  // ISO 8601
  finished_at: string | null,
  duration_seconds: number | null,
  steps_total: number,
  steps_completed: number,
  steps_failed: number,
  steps_blocked: number,
  active_step: string | null,
  failure_summary: {
    step_name: string,
    step_label: string,
    error_code: string | null,
    error_message: string | null
  } | null,
  status_summary: string,
  step_count: number,
  success_rate: number,  // 0-100
  is_manual_retry: boolean,
  trigger_source: string,  // "systemd", "manual_retry", "api", "cli"
  error_summary: string | null
}
```

**Example Request:**

```bash
curl "http://localhost:8000/api/v1/orchestration/runs?status=failed&limit=10"
```

**Example Response:**

```json
{
  "runs": [
    {
      "run_id": "7e0b7135-8129-4d47-b6e8-692b304384a7",
      "scope_key": "day:2026-03-26",
      "scope_date": "2026-03-26",
      "status": "failed",
      "started_at": "2026-03-26T23:10:45.123456",
      "finished_at": "2026-03-26T23:10:50.234567",
      "duration_seconds": 5,
      "steps_total": 7,
      "steps_completed": 2,
      "steps_failed": 1,
      "steps_blocked": 4,
      "active_step": null,
      "failure_summary": {
        "step_name": "daily_explanation",
        "step_label": "Daily explanation",
        "error_code": "validation_error",
        "error_message": "Invalid day_key format"
      },
      "status_summary": "failed_in:Daily explanation",
      "step_count": 7,
      "success_rate": 28.57,
      "is_manual_retry": false,
      "trigger_source": "systemd",
      "error_summary": "Invalid day_key format"
    }
  ],
  "total": 6,
  "limit": 10,
  "offset": 0
}
```

---

### GET /api/v1/orchestration/runs/stats

**Summary:** Get aggregated orchestration run statistics over a time period.

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `days_back` | integer | No | 7 | Number of days to aggregate (1-90) |

**Response:** `OrchestrationRunStatsResponse`

```typescript
{
  period_days: number,
  total_runs: number,
  successful_runs: number,
  failed_runs: number,
  avg_duration_seconds: number | null,
  success_rate_percent: number,
  failure_reasons: Record<string, number>
}
```

**Example Request:**

```bash
curl "http://localhost:8000/api/v1/orchestration/runs/stats?days_back=7"
```

**Example Response:**

```json
{
  "period_days": 7,
  "total_runs": 14,
  "successful_runs": 8,
  "failed_runs": 6,
  "avg_duration_seconds": 4.33,
  "success_rate_percent": 57.1,
  "failure_reasons": {
    "validation_error": 5,
    "step_execution_error": 1
  }
}
```

---

### POST /api/v1/orchestration/runs/{run_id}/retry

**Summary:** Retry a failed or cancelled orchestration run by creating a new independent run for the same scope.

**Path Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `run_id` | string | Yes | ID of the failed/cancelled run to retry |

**Request Body:** `RetryRunRequest`

```typescript
{
  force?: boolean  // Optional, default false (reserved for future use)
}
```

**Response:** `RetryRunResponse`

```typescript
{
  success: boolean,
  new_run_id: string,
  message: string
}
```

**Behavior:**

- Creates a **new independent run** with fresh execution state
- Original failed run is **preserved unchanged**
- New run includes retry metadata:
  - `trigger_source: "manual_retry"`
  - `original_run_id: <original_run_id>`
  - `retry_timestamp: <ISO 8601>`
- New run executes all steps from scratch (does not resume)

**Error Responses:**

| Status | Error | Description |
|--------|-------|-------------|
| 400 | `invalid_state` | Run cannot be retried (not failed/cancelled) |
| 404 | `not_found` | Run ID does not exist |
| 409 | `conflict` | Another run is already in progress for this scope |
| 500 | `database_error` | Other database errors |

**Example Request:**

```bash
curl -X POST "http://localhost:8000/api/v1/orchestration/runs/7e0b7135-8129-4d47-b6e8-692b304384a7/retry" \
  -H "Content-Type: application/json" \
  -d '{}'
```

**Example Success Response:**

```json
{
  "success": true,
  "new_run_id": "28219b98-9a28-4aef-83f1-eefc497d047d",
  "message": "Retry initiated for scope day:2026-03-26"
}
```

**Example Error Response (400):**

```json
{
  "detail": "Cannot retry run 7e0b7135-8129-4d47-b6e8-692b304384a7 with status completed"
}
```

---

## Filtering and Pagination

### Status Filtering

The `status` query parameter accepts:

- `completed` — successfully finished runs
- `failed` — runs with at least one failed step
- `running` — currently executing runs
- `pending` — queued but not started
- `cancelled` — manually cancelled runs

### Date Range Filtering

- `start_date` and `end_date` use `YYYY-MM-DD` format
- Filters by `started_at` timestamp
- Both parameters are optional and can be used independently
- Date range is inclusive

**Example:**

```bash
# Runs started between March 20 and March 26
curl "http://localhost:8000/api/v1/orchestration/runs?start_date=2026-03-20&end_date=2026-03-26"
```

### Pagination

- `limit` controls page size (1-100, default 20)
- `offset` controls page start (0-based)
- `total` in response indicates total matching runs

**Example:**

```bash
# Page 1 (first 10 runs)
curl "http://localhost:8000/api/v1/orchestration/runs?limit=10&offset=0"

# Page 2 (next 10 runs)
curl "http://localhost:8000/api/v1/orchestration/runs?limit=10&offset=10"
```

---

## Retry Semantics

**Important:** Retry creates a **new independent run**, not a resume operation.

### What Happens on Retry

1. Original run validation:
   - Must exist
   - Must be in `failed` or `cancelled` state
   - Scope lock must be available

2. New run creation:
   - New `run_id` generated
   - Same `scope_key` as original
   - Fresh execution state (all steps pending)
   - Retry metadata added to `metadata_json`

3. Execution:
   - All steps execute from scratch
   - No state carried over from original run
   - Original run remains unchanged in database

### Retry Metadata

New run includes:

```json
{
  "trigger_source": "manual_retry",
  "original_run_id": "7e0b7135-8129-4d47-b6e8-692b304384a7",
  "retry_timestamp": "2026-03-26T23:15:00.123456"
}
```

This metadata is used to:
- Set `is_manual_retry: true` in UI
- Display "Manual retry" badge
- Link back to original failed run

---

## Integration with Existing Endpoints

Stage 9 endpoints complement existing orchestration endpoints:

- `GET /api/v1/orchestration/status` — latest run status (unchanged)
- `GET /api/v1/orchestration/runs/{run_id}` — run detail (unchanged)

The enhanced `/runs` endpoint replaces the need for a separate history endpoint.

---

## Frontend Integration

### TypeScript Types

```typescript
interface OrchestrationRunSummary {
  run_id: string
  scope_key: string
  scope_date: string | null
  status: string
  started_at: string
  finished_at: string | null
  duration_seconds: number | null
  steps_total: number
  steps_completed: number
  steps_failed: number
  steps_blocked: number
  active_step: string | null
  failure_summary: OrchestrationFailureSummary | null
  status_summary: string
  step_count: number
  success_rate: number
  is_manual_retry: boolean
  trigger_source: string
  error_summary: string | null
}

interface OrchestrationRunStatsResponse {
  period_days: number
  total_runs: number
  successful_runs: number
  failed_runs: number
  avg_duration_seconds: number | null
  success_rate_percent: number
  failure_reasons: Record<string, number>
}

interface RetryRunResponse {
  success: boolean
  new_run_id: string
  message: string
}
```

### API Client Methods

```typescript
// In src/api/orchestration.ts
async getRuns(params?: {
  limit?: number
  offset?: number
  status?: string
  start_date?: string
  end_date?: string
}): Promise<OrchestrationRunListResponse>

async getStats(params?: {
  days_back?: number
}): Promise<OrchestrationRunStatsResponse>

async retryRun(runId: string): Promise<RetryRunResponse>
```

---

## Verification

All endpoints are covered by integration tests in `tests/integration/test_orchestration_api.py`:

- `test_get_orchestration_run_stats` — stats endpoint
- `test_retry_failed_run_success` — retry creates new run
- `test_retry_cancelled_run_success` — retry works for cancelled runs
- `test_retry_non_retryable_run_fails` — validation for completed runs
- `test_retry_nonexistent_run_fails` — 404 handling

QA verification report: `docs/STAGE9_QA_REPORT.md`

---

## Related Documentation

- `docs/STAGE9_OBSERVABILITY_ARCHITECTURE.md` — architecture and data flow
- `docs/PHASE9_DAILY_ORCHESTRATION.md` — orchestration feature overview
- `STAGE9_IMPLEMENTATION_SUMMARY.md` — implementation details
- `STAGE9_FIXES_SUMMARY.md` — retry semantics fix
