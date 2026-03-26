# Stage 9 Critical Fixes Summary

## Overview
Fixed three critical issues in Stage 9 orchestration implementation before commit.

---

## Issue 1: Retry Semantics Fixed ✅

### Problem
- `retry_failed_run()` called `execute_pipeline()` for the same scope
- `execute_pipeline()` used `find_active_run()` which treated `failed` as active
- Result: retry would resume the old failed run instead of creating a fresh new run

### Solution
**Modified files:**
- `opti/domains/orchestration/service.py`

**Changes:**
1. Added `force_new_run: bool = False` parameter to `execute_pipeline()`
2. Updated logic: `existing_run = None if force_new_run else await self.repository.find_active_run(scope_key)`
3. Modified `retry_failed_run()` to pass `force_new_run=True`
4. Updated docstring to document the new parameter

**Result:**
- Retry now creates a truly independent new run with fresh status
- Original failed run keeps its failed status unchanged
- New run has proper retry metadata: `trigger_source="manual_retry"`, `original_run_id`, `retry_timestamp`

---

## Issue 2: Integration Tests Added ✅

### Problem
- No tests for `/runs/stats` endpoint
- No tests for `/runs/{run_id}/retry` endpoint
- Missing validation that retry creates new run (not resume)

### Solution
**Modified file:**
- `tests/integration/test_orchestration_api.py`

**New tests added:**

1. **`test_get_orchestration_run_stats`**
   - Tests `/runs/stats` endpoint with default 7-day period
   - Tests custom `days_back` parameter (10 days)
   - Validates aggregated statistics: total_runs, successful_runs, failed_runs, success_rate_percent
   - Verifies date range filtering works correctly

2. **`test_retry_failed_run_success`**
   - Tests `/runs/{run_id}/retry` for failed runs
   - Validates new run is created with different run_id
   - Checks retry metadata is properly set
   - Verifies original failed run remains unchanged
   - **Critical assertion:** Confirms 2 runs exist for same scope (proves new run, not resume)

3. **`test_retry_cancelled_run_success`**
   - Tests retry works for cancelled runs too
   - Same validation as failed run test
   - Confirms scope isolation

4. **`test_retry_non_retryable_run_fails`**
   - Tests that completed runs cannot be retried
   - Validates 400 error response

5. **`test_retry_nonexistent_run_fails`**
   - Tests 404 error for non-existent run_id

**Test results:**
```
11 passed, 9 warnings in 16.54s
```

---

## Issue 3: i18n Translations Added ✅

### Problem
- Hardcoded English strings in `OrchestrationSection.vue`
- Missing translations for new UI labels

### Solution
**Modified files:**
- `opti-frontend/src/features/orchestration/OrchestrationSection.vue`
- `opti-frontend/src/lang/en.ts`
- `opti-frontend/src/lang/ru.ts`
- `opti/domains/orchestration/presenters.py` (fixed step labels)

**Replaced hardcoded strings:**

| Old (hardcoded) | New (i18n key) |
|----------------|----------------|
| `Statistics (last {days} days)` | `t.orchestration.statPanelTitle` |
| `Total runs` | `t.orchestration.statTotalRuns` |
| `Successful` | `t.orchestration.statSuccessful` |
| `Failed` | `t.orchestration.statFailed` |
| `Success rate` | `t.orchestration.statSuccessRate` |
| `Average duration` | `t.orchestration.statAverageDuration` |
| `Status` | `t.orchestration.filterStatus` |
| `All statuses` | `t.orchestration.filterAllStatuses` |
| `Start date` | `t.orchestration.filterStartDate` |
| `End date` | `t.orchestration.filterEndDate` |
| `Apply filters` | `t.orchestration.applyFilters` |
| `Retry` | `t.orchestration.retryButton` |
| `Manual retry` | `t.orchestration.retryBadge` |
| `Page {current} of {total}` | `t.orchestration.pageInfo` |

**New translations added:**

**English (`en.ts`):**
```typescript
statPanelTitle: 'Statistics (last {days} days)',
statTotalRuns: 'Total runs',
statSuccessful: 'Successful',
statFailed: 'Failed',
statSuccessRate: 'Success rate',
statAverageDuration: 'Average duration',
filterStatus: 'Status',
filterAllStatuses: 'All statuses',
filterStartDate: 'Start date',
filterEndDate: 'End date',
applyFilters: 'Apply filters',
retryButton: 'Retry',
retryBadge: 'Manual retry',
pageInfo: 'Page {current} of {total}',
```

**Russian (`ru.ts`):**
```typescript
statPanelTitle: "Статистика (последние {days} дней)",
statTotalRuns: "Всего запусков",
statSuccessful: "Успешных",
statFailed: "С ошибкой",
statSuccessRate: "Успешность",
statAverageDuration: "Средняя длительность",
filterStatus: "Статус",
filterAllStatuses: "Все статусы",
filterStartDate: "Дата начала",
filterEndDate: "Дата окончания",
applyFilters: "Применить фильтры",
retryButton: "Повторить",
retryBadge: "Ручной повтор",
pageInfo: "Страница {current} из {total}",
```

**Backend presenter fix:**
- Fixed `STEP_LABELS` in `presenters.py` to use proper English labels instead of raw step names
- Changed `"daily_explanation": "daily_explanation"` → `"daily_explanation": "Daily explanation"`

---

## Manual Verification Steps

### 1. Verify Retry Creates New Run

```bash
# Start the backend
cd /home/claw/.openclaw/workspace/opti
.venv/bin/python -m opti.cli.orchestration_cli execute --scope day:2026-03-26

# Simulate a failure (or wait for natural failure)
# Then retry via API:
curl -X POST http://localhost:8000/api/v1/orchestration/runs/{failed_run_id}/retry

# Check database to confirm 2 runs exist for same scope:
sqlite3 opti.db "SELECT run_id, scope_key, status FROM orchestration_runs WHERE scope_key = 'day:2026-03-26';"
```

**Expected result:**
- Two rows returned
- First run: status = `failed`
- Second run: status = `pending` or `completed` (depending on execution)
- Different `run_id` values

### 2. Verify Stats Endpoint

```bash
# Get 7-day stats
curl http://localhost:8000/api/v1/orchestration/runs/stats

# Get 30-day stats
curl http://localhost:8000/api/v1/orchestration/runs/stats?days_back=30
```

**Expected response:**
```json
{
  "period_days": 7,
  "total_runs": 5,
  "successful_runs": 4,
  "failed_runs": 1,
  "avg_duration_seconds": 45.2,
  "success_rate_percent": 80.0,
  "failure_reasons": {}
}
```

### 3. Verify UI Translations

```bash
# Start frontend dev server
cd /home/claw/.openclaw/workspace/opti/opti-frontend
npm run dev
```

**Check in browser:**
1. Open http://localhost:5173
2. Navigate to Orchestration section
3. Switch language between English and Russian
4. Verify all labels translate properly:
   - Stats panel header
   - Filter labels
   - Retry button
   - Pagination text
   - No hardcoded English strings visible in Russian mode

### 4. Run Full Test Suite

```bash
cd /home/claw/.openclaw/workspace/opti
.venv/bin/python -m pytest tests/integration/test_orchestration_api.py -v
```

**Expected:**
```
11 passed, 9 warnings in ~16s
```

---

## Files Modified

### Backend
- `opti/domains/orchestration/service.py` - Added `force_new_run` parameter
- `opti/domains/orchestration/presenters.py` - Fixed step labels
- `tests/integration/test_orchestration_api.py` - Added 5 new tests

### Frontend
- `opti-frontend/src/features/orchestration/OrchestrationSection.vue` - Replaced hardcoded strings
- `opti-frontend/src/lang/en.ts` - Added 14 new translation keys
- `opti-frontend/src/lang/ru.ts` - Added 14 new translation keys

---

## Validation Summary

✅ **Retry semantics:** Fixed - creates new independent run  
✅ **Integration tests:** Added - 5 new tests, all passing  
✅ **i18n translations:** Complete - no hardcoded strings remain  
✅ **Test suite:** All 11 tests passing  
✅ **Backward compatibility:** Preserved - `force_new_run` defaults to `False`

**Stage 9 is ready for commit.**
