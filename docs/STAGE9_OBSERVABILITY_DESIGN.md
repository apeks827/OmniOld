# STAGE 9: Visibility & Observability for Scheduled Runs - Design

**Date:** 2026-03-26  
**Context:** Daily orchestration runs are automated via systemd timer, but visibility is limited. This document designs the observability layer to provide historical run visibility, distinguish success/failure, show duration/stats, and enable manual retries.

---

## 1. Current Situation

**Daily orchestration runs:**
- Automated via user-level systemd timer (06:00 local time)
- Stored in `orchestration_runs` table with step-level detail
- UI shows current run status but no historical view
- Failed runs can go unnoticed
- No manual retry capability from UI

**Existing schema:**
- `orchestration_runs` table with status, timestamps, step counts
- `orchestration_steps` with per-step status and summary
- `orchestration_step_attempts` with error details
- API endpoints: `/status`, `/runs`, `/runs/{run_id}`
- Vue store and components in Settings page

**Missing:**
- Historical run visibility
- Success/failure distinction per run
- Duration and basic stats display
- Manual retry capability
- Integration with systemd journal logs

---

## 2. Requirements

### 2.1 Functional Requirements

**RF1: Historical Run Display**
- Show historical runs in UI (last N days)
- Distinguish success/failure/status per run
- Show duration and basic stats
- Allow manual retry from UI if failed

**RF2: Data Leverage**
- Leverage existing `orchestration_runs` data
- Minimal invasive changes
- Should work for both scheduled and manual runs

**RF3: Pagination & Filtering**
- Handle pagination/filtering of historical runs
- Support status filtering (success/failed/running)
- Date range filtering (last N days)

### 2.2 Non-Functional Requirements

**RN1: Performance**
- UI should load quickly even with many historical runs
- API endpoints should be efficient
- Pagination prevents large data transfers

**RN2: Consistency**
- UI should reflect accurate run status
- Retry mechanism should be safe and idempotent
- Data should be consistent across views

---

## 3. API Design

### 3.1 New API Endpoints

**Endpoint 1: Enhanced Run List with Stats**
```
GET /api/v1/orchestration/runs
Query Parameters:
  - limit (int, default=20, max=100): Page size
  - offset (int, default=0): Page offset
  - status (string, optional): Filter by status (completed, failed, running, pending)
  - from_date (string, optional): ISO date filter (e.g., "2026-03-20")
  - to_date (string, optional): ISO date filter (e.g., "2026-03-26")
  - sort (string, default="desc"): Sort order (asc, desc)

Response: OrchestrationRunListResponse (extends current)
```

**Enhanced Response Structure:**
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
  // NEW FIELDS
  is_manual_retry: boolean  // True if triggered manually vs scheduled
  trigger_source: string    // "systemd", "cli", "api", etc.
  error_summary: string | null  // Short error summary for failed runs
}
```

**Endpoint 2: Manual Retry Trigger**
```
POST /api/v1/orchestration/runs/{run_id}/retry
Request Body: { force: boolean } (optional, default false)
Response: 
  - 200: { success: true, new_run_id: string }
  - 400: { error: "invalid_state", message: "Run is not failed" }
  - 409: { error: "conflict", message: "Another run is in progress for this scope" }
```

**Endpoint 3: Run Summary Stats**
```
GET /api/v1/orchestration/runs/stats
Query Parameters:
  - days_back (int, default=7): Number of days to aggregate
  - pipeline_type (string, default="daily_orchestration")

Response:
{
  period_days: number
  total_runs: number
  successful_runs: number
  failed_runs: number
  avg_duration_seconds: number | null
  success_rate_percent: number
  failure_reasons: {
    [error_code: string]: number
  }
}
```

### 3.2 API Implementation Plan

**File: `opti/api/v1/orchestration.py`**
- Add `/retry` endpoint handler
- Add `/stats` endpoint handler  
- Enhance `/runs` endpoint with new query parameters
- Add `is_manual_retry` and `trigger_source` to presenter

**File: `opti/domains/orchestration/presenters.py`**
- Extend `OrchestrationRunSummary` model
- Add `trigger_source` extraction from metadata
- Add `is_manual_retry` detection from metadata
- Add `error_summary` for failed runs

**File: `opti/domains/orchestration/service.py`**
- Add `retry_failed_run` method that creates new run for same scope
- Validate run state before retry
- Handle concurrent run prevention

---

## 4. UI Design

### 4.1 Component Modifications

**File: `opti-frontend/src/features/orchestration/OrchestrationSection.vue`**
- Add date range filter controls
- Add status filter dropdown
- Add retry button for failed runs
- Add summary statistics panel
- Add pagination controls
- Add error summary badges for failed runs

**New UI Elements:**
```vue
<!-- Filters Section -->
<div class="flex flex-wrap gap-4 mb-4">
  <div>
    <label class="block text-sm font-medium text-gray-700">Date Range</label>
    <div class="flex gap-2 mt-1">
      <input type="date" v-model="filters.fromDate" class="rounded border-gray-300" />
      <input type="date" v-model="filters.toDate" class="rounded border-gray-300" />
    </div>
  </div>
  <div>
    <label class="block text-sm font-medium text-gray-700">Status</label>
    <select v-model="filters.status" class="rounded border-gray-300">
      <option value="">All</option>
      <option value="completed">Success</option>
      <option value="failed">Failed</option>
      <option value="running">Running</option>
      <option value="pending">Pending</option>
    </select>
  </div>
</div>

<!-- Stats Summary Panel -->
<div class="grid grid-cols-4 gap-4 mb-6">
  <div class="bg-blue-50 p-4 rounded-lg">
    <div class="text-2xl font-bold">{{ stats.totalRuns }}</div>
    <div class="text-sm text-gray-600">Total Runs</div>
  </div>
  <div class="bg-green-50 p-4 rounded-lg">
    <div class="text-2xl font-bold">{{ stats.successRate }}%</div>
    <div class="text-sm text-gray-600">Success Rate</div>
  </div>
  <div class="bg-red-50 p-4 rounded-lg">
    <div class="text-2xl font-bold">{{ stats.failedRuns }}</div>
    <div class="text-sm text-gray-600">Failed Runs</div>
  </div>
  <div class="bg-purple-50 p-4 rounded-lg">
    <div class="text-2xl font-bold">{{ stats.avgDuration }}</div>
    <div class="text-sm text-gray-600">Avg Duration</div>
  </div>
</div>

<!-- Enhanced Run List -->
<div v-for="run in orchestrationStore.runs" :key="run.run_id" class="...">
  <div class="flex justify-between items-center">
    <div class="flex items-center gap-3">
      <!-- Status badge -->
      <span :class="statusBadgeClass(run.status)">
        {{ getStatusLabel(run.status) }}
      </span>
      <!-- Manual retry indicator -->
      <span v-if="run.is_manual_retry" class="text-xs bg-yellow-100 text-yellow-800 px-2 py-0.5 rounded">
        Manual
      </span>
    </div>
    <div class="flex gap-2">
      <!-- Retry button for failed runs -->
      <button 
        v-if="run.status === 'failed'"
        @click="handleRetryRun(run)"
        class="text-sm px-3 py-1 bg-blue-100 hover:bg-blue-200 rounded"
      >
        Retry
      </button>
    </div>
  </div>
  <!-- Error summary for failed runs -->
  <div v-if="run.status === 'failed' && run.error_summary" class="text-xs text-red-600 mt-1">
    {{ run.error_summary }}
  </div>
</div>

<!-- Pagination Controls -->
<div class="flex justify-between items-center mt-4">
  <button 
    @click="prevPage" 
    :disabled="orchestrationStore.offset <= 0"
    class="px-4 py-2 rounded border disabled:opacity-50"
  >
    Previous
  </button>
  <div class="text-sm text-gray-600">
    {{ orchestrationStore.offset + 1 }} - {{ Math.min(orchestrationStore.offset + orchestrationStore.limit, orchestrationStore.total) }} of {{ orchestrationStore.total }}
  </div>
  <button 
    @click="nextPage" 
    :disabled="orchestrationStore.offset + orchestrationStore.limit >= orchestrationStore.total"
    class="px-4 py-2 rounded border disabled:opacity-50"
  >
    Next
  </button>
</div>
```

### 4.2 Store Enhancements

**File: `opti-frontend/src/stores/orchestration.ts`**
- Add `fetchStats()` method
- Add `retryRun()` method
- Add `filters` state for date/status filtering
- Add `stats` state for summary data
- Add pagination helpers

**New Store Methods:**
```typescript
// Add to store
const filters = ref({
  status: '',
  fromDate: '',
  toDate: '',
  sort: 'desc'
})

const stats = ref({
  totalRuns: 0,
  successfulRuns: 0,
  failedRuns: 0,
  successRate: 0,
  avgDuration: '—'
})

const retryRun = async (runId: string) => {
  loadingRunDetail.value = true
  try {
    const response = await orchestrationApi.retryRun(runId)
    if (response.error) {
      setError(response.error)
      return false
    }
    // Refresh current run and list
    await fetchRun(runId)
    await fetchRuns()
    return true
  } catch (error) {
    setError({
      code: 'retry_failed',
      message: 'Failed to retry run',
      details: {},
    })
    return false
  } finally {
    loadingRunDetail.value = false
  }
}

const fetchStats = async (daysBack: number = 7) => {
  try {
    const response = await orchestrationApi.getStats({ daysBack })
    if (response.data) {
      stats.value = response.data
    }
  } catch (error) {
    console.error('Failed to fetch stats:', error)
  }
}
```

### 4.3 API Client Extensions

**File: `opti-frontend/src/api/orchestration.ts`**
- Add `retryRun()` method
- Add `getStats()` method
- Add enhanced `getRuns()` with new parameters

---

## 5. Data Flow Design

### 5.1 Normal Flow: Historical Run Display

```
UI: User opens orchestration section
├── Store: fetchStats(daysBack=7)
│   └── API: GET /api/v1/orchestration/runs/stats?days_back=7
│       └── Service: Aggregate run statistics from orchestration_runs
│           └── DB: Query runs table with date grouping
├── Store: fetchRuns(limit=20, offset=0, status=null)
│   └── API: GET /api/v1/orchestration/runs?limit=20&offset=0
│       └── Presenter: Convert OrchestrationRun objects to UI models
│           └── DB: Query orchestration_runs with joins to steps/attempts
└── UI: Display runs list with stats summary
```

### 5.2 Retry Flow: Manual Retry of Failed Run

```
UI: User clicks "Retry" on failed run
├── Store: retryRun(runId)
│   ├── API: POST /api/v1/orchestration/runs/{runId}/retry
│   │   ├── Service: Validate run is failed, create new run for same scope
│   │   │   ├── Repository: Check for active locks, create new run
│   │   │   └── Service: Execute pipeline for same scope key
│   │   └── API: Return new run ID
│   ├── Store: fetchRun(newRunId) to show new run status
│   └── Store: refresh run list
└── UI: Shows new run in progress
```

### 5.3 Filter Flow: Date/Status Filtering

```
UI: User changes date range or status filter
├── Store: fetchRuns(limit=20, offset=0, status=filter, from_date=range)
│   └── API: GET /api/v1/orchestration/runs?status=failed&from_date=2026-03-20
│       └── Repository: Apply WHERE clauses for filters
│           └── DB: Return filtered runs
└── UI: Updates runs list with filtered results
```

---

## 6. Implementation Complexity Assessment

### 6.1 Backend Complexity: Medium

**Files to Modify:**
- `opti/api/v1/orchestration.py` - New endpoints (2-3 hours)
- `opti/domains/orchestration/presenters.py` - Extended models (2 hours)
- `opti/domains/orchestration/service.py` - Retry logic (3 hours)
- `opti/domains/orchestration/repository.py` - Enhanced queries (2 hours)

**New Files:**
- None (extensions to existing)

**Testing:**
- Add integration tests for new endpoints (2 hours)
- Add unit tests for retry logic (2 hours)

**Total Backend Time:** ~11 hours

### 6.2 Frontend Complexity: Medium-High

**Files to Modify:**
- `opti-frontend/src/features/orchestration/OrchestrationSection.vue` - Major UI changes (4-5 hours)
- `opti-frontend/src/stores/orchestration.ts` - New methods and state (3 hours)
- `opti-frontend/src/api/orchestration.ts` - New API methods (1 hour)

**New Components:**
- Potentially reusable filter components (2 hours)

**Testing:**
- Update component tests for new functionality (2 hours)

**Total Frontend Time:** ~12 hours

### 6.3 Database Complexity: Low

**Schema Changes:** None (leverage existing tables)

**Indexes Needed:** May need new indexes for date filtering:
```sql
CREATE INDEX IF NOT EXISTS idx_orchestration_runs_date_status ON orchestration_runs(started_at, status);
CREATE INDEX IF NOT EXISTS idx_orchestration_runs_pipeline_date ON orchestration_runs(pipeline_type, started_at);
```

**Total DB Time:** ~1 hour

### 6.4 Total Complexity: Medium

- **Backend:** 11 hours
- **Frontend:** 12 hours  
- **DB/Infrastructure:** 1 hour
- **Testing:** 4 hours
- **Total Estimate:** ~28 hours

---

## 7. Risk Mitigation

### 7.1 Performance Risk
**Risk:** Large number of historical runs degrades UI performance
**Mitigation:** 
- Implement pagination (already in current API)
- Add database indexes for date/status filtering
- Limit default date range to recent days

### 7.2 Data Consistency Risk
**Risk:** Retry might create inconsistent state
**Mitigation:**
- Use same orchestration service logic for retries
- Validate run state before retry
- Preserve original run data, create new run

### 7.3 Systemd Integration Risk
**Risk:** No direct integration with systemd journal logs
**Mitigation:**
- Focus on application-level visibility (orchestration_runs table)
- Systemd logs remain available via `journalctl` for infrastructure issues
- Consider systemd integration in future stage if needed

---

## 8. Future Considerations

### 8.1 Systemd Integration
- Parse systemd journal logs for orchestration runs
- Correlate systemd service status with app-level run status
- Add systemd-specific metadata to run records

### 8.2 Alerting
- Email/push notifications for failed runs
- Slack/Discord webhook integration
- Health check endpoints for monitoring tools

### 8.3 Advanced Analytics
- Historical trend analysis
- Performance degradation alerts
- Predictive failure detection

---

## 9. Success Criteria

**Stage 9 is complete when:**

1. ✅ UI displays historical orchestration runs with date range filtering
2. ✅ Success/failure status is clearly distinguished per run
3. ✅ Duration and basic stats are shown for each run
4. ✅ Failed runs can be retried from UI with manual retry button
5. ✅ Summary statistics panel shows success rates and trends
6. ✅ Pagination works properly for large run histories
7. ✅ Both scheduled (systemd) and manual runs are visible
8. ✅ Retry mechanism is safe and doesn't cause conflicts
9. ✅ API endpoints perform efficiently with large datasets
10. ✅ Error handling is graceful with user-friendly messages

**User-facing outcome:**
User can view historical orchestration runs, see which ones succeeded/failed, understand why failures occurred, and manually retry failed runs directly from the UI.

---

## 10. Implementation Sequence

1. **Backend:** Add new API endpoints and enhance presenters (3-4 days)
2. **Backend:** Implement retry logic and validation (1-2 days)
3. **Frontend:** Add filtering UI and pagination controls (2-3 days)
4. **Frontend:** Implement retry button and success/failure display (2-3 days)
5. **Frontend:** Add summary statistics panel (1 day)
6. **Testing:** End-to-end testing of all new functionality (1-2 days)
7. **Documentation:** Update API docs and user guides (0.5 days)

**Estimated Timeline:** 10-15 days total

---