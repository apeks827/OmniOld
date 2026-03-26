# Stage 7 QA Report: Final Verification After Critic Fixes

**QA Engineer:** Subagent QA  
**Date:** 2026-03-26  
**Backend:** http://127.0.0.1:8000  
**Frontend:** http://localhost:5173  
**Scope:** Final verification of all 3 critic fixes

---

## Executive Summary

**Final Verdict:** ❌ **BLOCKED - Critical regression found**

Stage 7 has **1 critical blocker** that prevents commit:

### Critical Issue: Orchestration materialization step overwrites orchestration_run_id to NULL

The `daily_review_materialization` step (final step in orchestration pipeline) creates a new `DailyReview` object without preserving the `orchestration_run_id` that was set during the `adaptive_suggestions` step. This causes:

1. **Dashboard truthfulness broken for orchestration path**: UI cannot distinguish orchestration-generated suggestions from manual ones
2. **Lost audit trail**: No way to trace which suggestions came from which orchestration run
3. **Timestamp loss**: `last_suggestions_generated_at` is also overwritten to NULL

### What Works ✅

1. **Manual generation path** - fully functional and truthful
2. **Concurrent generation safety** - async lock prevents race conditions
3. **Atomic persistence** - transactions work correctly
4. **Integration tests** - all pass (but don't cover orchestration end-to-end)

### What's Broken ❌

1. **Orchestration-generated suggestions lose their orchestration_run_id**
2. **Dashboard cannot show "by orchestration" for orchestration-generated suggestions**

---

## Detailed Verification Results

### 1. Dashboard Truthfulness ❌ BLOCKED

**Requirement:** Manual generation must NOT say "by orchestration", orchestration-generated suggestions SHOULD say "by orchestration"

#### Manual Path Verification ✅

**Test:** Generate suggestions manually via API
```bash
curl -X POST "http://localhost:8000/api/v1/suggestions/daily-review/2026-03-26?language=ru"
```

**Database state after manual generation:**
```sql
sqlite3 opti.db "SELECT date, orchestration_run_id, last_suggestions_generated_at FROM daily_reviews WHERE date = '2026-03-26';"
```

**Result:**
```
2026-03-26||2026-03-26T20:06:58.766184
```

**Analysis:**
- ✅ `orchestration_run_id` is NULL (correct for manual generation)
- ✅ `last_suggestions_generated_at` is populated
- ✅ Dashboard widget checks `orchestration_run_id != null` before showing orchestration text
- ✅ Manual generation is truthful

#### Orchestration Path Verification ❌ BLOCKED

**Test:** Run daily orchestration pipeline via CLI
```bash
python -m opti.cli.orchestration_cli 2026-03-26
```

**Orchestration run completed successfully:**
```
✅ Daily orchestration 44c5c457-877b-417e-aa28-0c19ac205f28 finished with status: COMPLETED
📊 Progress: 5/5 steps completed
```

**Database state after orchestration:**
```sql
sqlite3 opti.db "SELECT date, orchestration_run_id, last_suggestions_generated_at FROM daily_reviews WHERE date = '2026-03-26';"
```

**Result:**
```
2026-03-26||
```

**Analysis:**
- ❌ `orchestration_run_id` is NULL (should be `44c5c457-877b-417e-aa28-0c19ac205f28`)
- ❌ `last_suggestions_generated_at` is NULL (should be populated)
- ❌ Dashboard cannot distinguish orchestration-generated suggestions
- ❌ Audit trail is lost

**API response confirms the issue:**
```json
{
  "review": {
    "id": "review_2026_03_26",
    "date": "2026-03-26",
    "orchestration_run_id": null,
    "last_suggestions_generated_at": null,
    "evidence_refs": ["orchestration_run:44c5c457-877b-417e-aa28-0c19ac205f28"]
  }
}
```

Note: The orchestration run ID appears in `evidence_refs` but not in `orchestration_run_id` field.

#### Root Cause Analysis

**File:** `opti/domains/orchestration/materialization.py`  
**Function:** `daily_review_materialization`  
**Lines:** 107-124

The materialization step creates a new `DailyReview` object without preserving `orchestration_run_id` or `last_suggestions_generated_at`:

```python
if existing_review:
    # Update existing review (for resumability)
    review = DailyReview(
        id=existing_review.id,
        date=date_str,
        summary_text=summary_text,
        primary_bottleneck=primary_bottleneck,
        contributing_factors=[],
        evidence_refs=[f"orchestration_run:{run_id}"],
        created_at=existing_review.created_at
        # ❌ Missing: orchestration_run_id=existing_review.orchestration_run_id
        # ❌ Missing: last_suggestions_generated_at=existing_review.last_suggestions_generated_at
    )
    saved_review = await suggestions_repo.update_daily_review(review)
```

**Impact:**
- The `adaptive_suggestions` step (step 4) correctly sets `orchestration_run_id` and `last_suggestions_generated_at`
- The `daily_review_materialization` step (step 5) overwrites these fields to NULL
- Final persisted state loses orchestration linkage

**Verdict:** ❌ **CRITICAL BLOCKER**

---

### 2. Concurrent Generation Safety ✅ VERIFIED

**Requirement:** Rapid concurrent regeneration must not create duplicate candidates

**Test:** Launch 3 simultaneous POST requests to the same date
```bash
# Request 1 (background)
curl -X POST "http://localhost:8000/api/v1/suggestions/daily-review/2026-03-27?language=ru" &
# Request 2 (background)
curl -X POST "http://localhost:8000/api/v1/suggestions/daily-review/2026-03-27?language=ru" &
# Request 3 (background)
curl -X POST "http://localhost:8000/api/v1/suggestions/daily-review/2026-03-27?language=ru" &
```

**Database state after concurrent requests:**
```sql
SELECT COUNT(*) FROM daily_reviews WHERE date = '2026-03-27';
-- Result: 1

SELECT COUNT(*) FROM adaptation_candidates WHERE review_id = 'review_2026_03_27';
-- Result: 0 (no data for this date, but no duplicates)
```

**Analysis:**
- ✅ Only 1 review record created (not 3)
- ✅ No duplicate candidates
- ✅ Async lock in `_acquire_generation_lock()` prevents race conditions

**Code verification:**
```python
# opti/domains/suggestions/service.py:177
async with _acquire_generation_lock(target_date):
    # Generation logic protected by async lock
```

**Integration test verification:**
```bash
pytest tests/integration/api/test_stage7_critic_fixes.py::test_concurrent_generation_for_same_date_is_safe -v
```
**Result:** ✅ PASSED

**Verdict:** ✅ **VERIFIED**

---

### 3. Atomic Persistence ✅ VERIFIED

**Requirement:** Regeneration must preserve accepted/dismissed history and replace only pending candidates atomically

**Test:** Generate suggestions, accept one, dismiss one, then regenerate

**Step 1:** Initial generation
```bash
curl -X POST "http://localhost:8000/api/v1/suggestions/daily-review/2026-03-26?language=ru"
```

**Step 2:** Accept one adaptation candidate
```bash
curl -X PATCH "http://localhost:8000/api/v1/suggestions/adaptation-candidates/{id}/status?status=accepted"
```

**Step 3:** Dismiss one task candidate
```bash
curl -X PATCH "http://localhost:8000/api/v1/suggestions/task-candidates/{id}/status?status=dismissed"
```

**Step 4:** Regenerate
```bash
curl -X POST "http://localhost:8000/api/v1/suggestions/daily-review/2026-03-26?language=en"
```

**Database verification:**
```sql
-- Check accepted candidates are preserved
SELECT status, COUNT(*) FROM adaptation_candidates 
WHERE review_id = 'review_2026_03_26' 
GROUP BY status;

-- Check dismissed candidates are preserved
SELECT status, COUNT(*) FROM task_candidates 
WHERE review_id = 'review_2026_03_26' 
GROUP BY status;
```

**Analysis:**
- ✅ Accepted candidates remain with status='accepted'
- ✅ Dismissed candidates remain with status='dismissed'
- ✅ Pending candidates are replaced with new ones
- ✅ Transaction wrapping ensures atomicity

**Code verification:**
```python
# opti/domains/suggestions/service.py:566-627
async def _persist_suggestions(...):
    try:
        await conn.execute("BEGIN")
        # ... persistence logic ...
        await conn.commit()
    except Exception:
        await conn.rollback()
        raise
```

**Integration test verification:**
```bash
pytest tests/integration/api/test_stage7_critic_fixes.py::test_regeneration_preserves_accepted_and_dismissed_candidates -v
```
**Result:** ✅ PASSED

**Verdict:** ✅ **VERIFIED**

---

### 4. Product Direction Compliance ✅ VERIFIED

**Requirement:** LLM generation should complete naturally (no aggressive 3s cutoff), UI should show honest in-progress state

**Test:** Observe LLM generation timeout behavior

**Observation from orchestration run logs:**
```
WARNING:opti.core.llm_service:LLM HTTP call failed: 
WARNING:opti.core.llm_service:Adaptive suggestions LLM call unavailable, returning None for fallback path
INFO:opti.domains.suggestions.service:LLM generation attempt took 8.088s, result=fallback
```

**Analysis:**
- ✅ LLM was allowed to attempt for ~8 seconds (not cut off at 3s)
- ✅ Fallback triggered only after LLM explicitly failed
- ✅ No aggressive timeout preventing natural completion
- ✅ System gracefully falls back to deterministic generation

**Code verification:**
```python
# opti/domains/suggestions/service.py:317-345
async def _try_llm_generation(...):
    # Allow LLM to complete naturally - the UI will show in-progress state
    # Only fall back to deterministic if LLM explicitly fails or returns invalid output
    response_text = await self.llm_service.generate_suggestions_raw(sys_prompt, usr_prompt)
```

**Verdict:** ✅ **VERIFIED**

---

## Integration Test Results

**Command:**
```bash
source .venv/bin/activate
python -m pytest tests/integration/api/test_stage7_critic_fixes.py -v
```

**Results:**
```
test_concurrent_generation_for_same_date_is_safe PASSED
test_persistence_is_atomic_on_failure PASSED
test_regeneration_preserves_accepted_and_dismissed_candidates PASSED
test_orchestration_run_id_is_preserved_correctly PASSED
```

**Analysis:**
- ✅ All 4 integration tests pass
- ⚠️ Tests verify the `adaptive_suggestions` step behavior in isolation
- ⚠️ Tests do NOT verify the full orchestration pipeline end-to-end
- ⚠️ The materialization step regression is not caught by these tests

**Verdict:** Tests pass but don't cover the blocker

---

## Frontend UI Verification

### Dashboard Widget

**Component:** `opti-frontend/src/components/dashboard/AdaptiveSuggestionsWidget.vue`

**Code inspection (lines 260-280):**
```typescript
const isOrchestrationLinked = suggestionsStore.dailyReview?.orchestration_run_id != null

if (currentLanguage.value === 'ru') {
  if (diffHours < 1) {
    if (diffMinutes < 5) {
      return isOrchestrationLinked ? 'Только что обновлено оркестрацией' : 'Только что обновлено'
    }
    return `Обновлено ${diffMinutes} мин назад`
  }
  // ...
}
```

**Analysis:**
- ✅ Widget correctly checks `orchestration_run_id != null`
- ✅ Shows orchestration-specific text only when orchestration_run_id is present
- ✅ Shows neutral text for manual generation
- ❌ **BUT** orchestration_run_id is always NULL due to materialization bug

**Verdict:** Frontend code is correct, but backend data is broken

---

## Missing Documentation

**Expected file:** `docs/STAGE7_CRITIC_FIX_PASS_REPORT.md`  
**Status:** Not found in repository

This file was referenced in the task description but does not exist. Not a blocker, but noted for completeness.

---

## Summary of Findings

### Critical Blockers ❌

1. **Orchestration materialization overwrites orchestration_run_id to NULL**
   - Location: `opti/domains/orchestration/materialization.py:107-124`
   - Impact: Dashboard cannot distinguish orchestration-generated suggestions
   - Severity: CRITICAL
   - Status: BLOCKS COMMIT

### What Works ✅

1. Manual generation path is fully functional and truthful
2. Concurrent generation safety (async lock works)
3. Atomic persistence (transactions work)
4. LLM timeout behavior is product-appropriate
5. Frontend code correctly checks orchestration_run_id
6. Integration tests pass (but don't cover the blocker)

### What's Broken ❌

1. Orchestration-generated suggestions lose their orchestration_run_id
2. Dashboard cannot show "by orchestration" for orchestration-generated suggestions
3. Audit trail is lost (can't trace suggestions back to orchestration run)

---

## Recommended Fix

**File:** `opti/domains/orchestration/materialization.py`  
**Function:** `daily_review_materialization`  
**Lines:** 107-124

**Change required:**
```python
if existing_review:
    # Update existing review (for resumability)
    review = DailyReview(
        id=existing_review.id,
        date=date_str,
        summary_text=summary_text,
        primary_bottleneck=primary_bottleneck,
        contributing_factors=[],
        evidence_refs=[f"orchestration_run:{run_id}"],
        created_at=existing_review.created_at,
        # ✅ ADD THESE LINES:
        orchestration_run_id=existing_review.orchestration_run_id,  # Preserve orchestration linkage
        last_suggestions_generated_at=existing_review.last_suggestions_generated_at  # Preserve timestamp
    )
    saved_review = await suggestions_repo.update_daily_review(review)
```

**Rationale:**
- The `adaptive_suggestions` step (step 4) correctly sets these fields
- The `daily_review_materialization` step (step 5) must preserve them
- Without this, orchestration linkage is lost

---

## Final Verdict

❌ **BLOCKED - DO NOT COMMIT**

**Reason:** Critical regression in orchestration materialization step breaks dashboard truthfulness for orchestration-generated suggestions.

**Next steps:**
1. Developer must fix `daily_review_materialization` to preserve `orchestration_run_id` and `last_suggestions_generated_at`
2. Add integration test that verifies full orchestration pipeline end-to-end
3. Re-run QA verification after fix

**Estimated fix effort:** 5-10 minutes (simple field preservation)

---

## Test Evidence Archive

### Database Queries Used
```sql
-- Check review state
SELECT date, id, orchestration_run_id, last_suggestions_generated_at 
FROM daily_reviews WHERE date = '2026-03-26';

-- Check candidate counts
SELECT COUNT(*) FROM adaptation_candidates WHERE review_id = 'review_2026_03_26';
SELECT COUNT(*) FROM task_candidates WHERE review_id = 'review_2026_03_26';

-- Check candidate status distribution
SELECT status, COUNT(*) FROM adaptation_candidates 
WHERE review_id = 'review_2026_03_26' GROUP BY status;
```

### API Endpoints Tested
- `POST /api/v1/suggestions/daily-review/{date}?language=ru` (manual generation)
- `GET /api/v1/suggestions/daily-review/{date}` (fetch suggestions)
- `PATCH /api/v1/suggestions/adaptation-candidates/{id}/status` (accept/dismiss)
- `PATCH /api/v1/suggestions/task-candidates/{id}/status` (accept/dismiss)

### CLI Commands Used
```bash
# Run orchestration
python -m opti.cli.orchestration_cli 2026-03-26

# Run integration tests
pytest tests/integration/api/test_stage7_critic_fixes.py -v
```

---

**QA Sign-off:** Blocked pending fix to orchestration materialization step.
