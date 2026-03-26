# QA Report: Orchestration Foundation (Phase 9 Stage 1)

**Date:** 2026-03-26  
**Tester:** QA Engineer (subagent)  
**Scope:** Backend foundation for orchestration engine

---

## Executive Summary

The orchestration foundation is **partially functional** with critical gaps that prevent it from being production-ready. Core mechanics work (locking, step execution, attempt logging), but resume logic is broken and IMMEDIATE transactions are not implemented.

---

## What Works ✓

### 1. Migration Applies Cleanly
- All 13 migrations apply without errors
- Tables created successfully:
  - `orchestration_runs`
  - `orchestration_steps`
  - `orchestration_step_attempts`
  - `orchestration_scope_locks`

### 2. Basic Execution Flow
- Pipeline execution completes successfully
- Run status transitions: `pending` → `running` → `completed`
- Step execution works
- Step attempts are logged correctly (attempt_number = 1)
- Run counters update: `steps_completed = 1`, `steps_failed = 0`

### 3. Locking Prevents Concurrent Runs
- First run acquires lock and completes
- Second concurrent run fails with: `"Failed to acquire lock for scope ... - another run is in progress"`
- Lock is released after completion (0 active locks after run)
- **Verdict:** Locking behavior is correct

### 4. Step Attempt Logging
- Attempts are created with correct `attempt_number`
- Status transitions tracked: `running` → `completed`
- Foreign key relationships work

---

## What Fails ✗

### 1. Resume Logic is Broken (CRITICAL)
**Expected:** Second run with same scope should reuse existing run_id and skip completed steps  
**Actual:** Creates a new run_id every time

**Evidence:**
```
RESUME run1=60a2ce0b-abe9-4264-820f-9ec0af6c533d 
       run2=a6fd419f-9dc1-4308-801f-6698a66b2037 
       calls=2
```

- Two different run IDs created
- Step function called twice (should be called once)
- No resume detection logic in `OrchestrationService.execute_pipeline()`

**Root Cause:**  
`execute_pipeline()` always creates a new `run_id = str(uuid.uuid4())` without checking for existing runs with the same `scope_key`.

**Impact:** High  
- Idempotency broken
- Cannot safely retry failed pipelines
- Duplicate work on every invocation

---

### 2. IMMEDIATE Transactions Not Implemented (CRITICAL)
**Expected:** Each step should execute in an IMMEDIATE transaction to prevent lock escalation  
**Actual:** No explicit transaction control visible in code

**Evidence:**
- No `BEGIN IMMEDIATE` in `OrchestrationService._execute_step()`
- No transaction wrapper in `OrchestrationRepository`
- Relies on aiosqlite default behavior (deferred transactions)

**Impact:** High  
- Risk of lock escalation under concurrent load
- Potential for deadlocks in multi-step pipelines
- Not safe for production use

---

### 3. Locking Behavior is Basic (MEDIUM)
**Current State:**
- Lock acquisition works
- Lock release works
- Zombie lock recovery exists but not tested

**Missing:**
- No heartbeat mechanism tested
- No lock expiry verification
- No graceful handling of expired locks during execution
- Zombie recovery path not verified

**Impact:** Medium  
- Works for happy path
- May fail under abnormal termination scenarios

---

## What Needs Fixing (Priority Order)

### Priority 1: Resume Logic
**File:** `opti/domains/orchestration/service.py`  
**Method:** `execute_pipeline()`

**Required Changes:**
1. Before creating new run, check for existing run with same `scope_key`
2. If found and status is `completed`, return existing run
3. If found and status is `running` or `failed`, resume from last completed step
4. Only create new run if no existing run found

**Acceptance Criteria:**
- Same scope_key reuses same run_id
- Completed steps are skipped
- Step function called only once per step per scope

---

### Priority 2: IMMEDIATE Transactions
**File:** `opti/domains/orchestration/service.py`  
**Method:** `_execute_step()`

**Required Changes:**
1. Wrap step execution in explicit transaction:
   ```python
   await self.repository.connection.execute("BEGIN IMMEDIATE")
   try:
       # execute step
       await self.repository.connection.commit()
   except:
       await self.repository.connection.rollback()
       raise
   ```

**Acceptance Criteria:**
- Each step executes in IMMEDIATE transaction
- Lock escalation prevented
- Concurrent step execution safe

---

### Priority 3: Lock Heartbeat & Expiry
**File:** `opti/domains/orchestration/service.py`  
**Method:** `execute_pipeline()`

**Required Changes:**
1. Add background heartbeat task during execution
2. Verify zombie lock recovery works
3. Add lock expiry checks before each step

**Acceptance Criteria:**
- Long-running pipelines maintain lock
- Expired locks are recovered
- Zombie locks don't block new runs

---

### Priority 4: Error Handling & Observability
**Current State:** Basic error logging exists

**Missing:**
- Structured error codes for step failures
- Retry logic for transient failures
- Metrics/observability hooks
- Graceful degradation

**Impact:** Low (can be added incrementally)

---

## Test Coverage Assessment

### Tested:
- ✓ Basic execution flow
- ✓ Lock acquisition/release
- ✓ Concurrent lock prevention
- ✓ Step attempt logging
- ✓ Run counter updates

### Not Tested:
- ✗ Resume logic (broken, needs fix first)
- ✗ IMMEDIATE transactions (not implemented)
- ✗ Zombie lock recovery
- ✗ Lock heartbeat
- ✗ Multi-step pipelines with dependencies
- ✗ Step failure handling
- ✗ Retry logic
- ✗ Long-running step behavior

---

## Recommendation

**Stage 1 is NOT complete.** Do not proceed to Stage 2 (UI integration) until:

1. **Resume logic is fixed** (Priority 1)
2. **IMMEDIATE transactions are implemented** (Priority 2)
3. **Manual tests pass** for resume scenario

Locking and basic execution work well enough for initial development, but resume and transaction safety are **blockers** for any production use.

---

## Next Steps for Developer

1. Fix resume logic in `execute_pipeline()`
2. Add IMMEDIATE transaction wrapper in `_execute_step()`
3. Re-run manual tests to verify fixes
4. Add unit tests for resume scenario
5. Document transaction boundaries in code comments

**Estimated effort:** 2-4 hours for fixes + testing

---

**QA Sign-off:** ❌ Not ready for Stage 2  
**Blocker Count:** 2 critical issues
