# QA Checklist: Unified Error Storage Verification

## Context
After unified error storage implementation, initial error report showed `error_events` table is empty despite real runtime failures existing in other sources (e.g., `orchestration_step_attempts`).

## Root Issue
Error ingestion pipeline exists but is not yet connected to real runtime paths. Errors are fragmented across multiple sources instead of normalized into unified storage.

## Required Verification Steps

### 1. Backend Error Ingestion
- [ ] Restart backend with new error storage code
- [ ] Trigger intentional backend error (e.g., invalid API request)
- [ ] Verify error appears in `error_events` with:
  - `source = 'backend'`
  - `correlation_id` present
  - `error_type` and `message` populated
  - `stack_trace` captured

### 2. Frontend Error Ingestion
- [ ] Restart frontend with new error reporter code
- [ ] Trigger intentional frontend error (e.g., throw in component)
- [ ] Verify error appears in `error_events` with:
  - `source = 'frontend'`
  - `correlation_id` present (if from API call)
  - `context` includes route/component info
  - Error was sent to `/api/v1/errors/frontend`

### 3. Orchestration Failure Integration
- [ ] Verify orchestration step failures also write to `error_events`
- [ ] Check that `orchestration_step_attempts` failures are mirrored in unified storage
- [ ] Confirm correlation between orchestration run_id and error events

### 4. Cross-Layer Correlation
- [ ] Trigger API error that affects both frontend and backend
- [ ] Verify both errors share same `correlation_id`
- [ ] Confirm correlation query returns linked events

### 5. Error Report Quality
- [ ] Run error detection cron manually
- [ ] Verify report includes:
  - Real errors from `error_events` (not just "no data")
  - Analysis of orchestration failures
  - Cross-layer correlations when present
  - Actionable patterns and lessons

## Success Criteria
- [ ] `error_events` table contains real runtime errors after verification
- [ ] Backend, frontend, and orchestration errors all flow into unified storage
- [ ] Correlation IDs link related errors across layers
- [ ] Error detection cron produces actionable reports with real data
- [ ] No observability gaps: all runtime failures are captured

## Failure Modes to Check
- Backend errors only logged, not persisted
- Frontend errors not reaching backend endpoint
- Orchestration failures bypassing unified storage
- Correlation IDs not propagating correctly
- Error reporter batching/offline behavior not working

## Expected Outcome
After this verification, error detection cron should be able to:
1. Analyze real application errors from unified storage
2. Detect recurring patterns across frontend/backend
3. Correlate related failures via correlation_id
4. Generate actionable lessons for prevention
5. Provide complete operational visibility

## Notes
- This verification is now a **mandatory QA gate** before considering unified error storage "complete"
- Current state: infrastructure exists but not yet exercised in real runtime
- Goal: move from "empty storage" to "populated, actionable telemetry"'}? Wait malformed JSON. Need correct. Let's send correctly. +#+#+#+#+#+analysis to=functions.edit  彩神争霸快三json code omitted? Need proper tool call in commentary. Let's redo.еиҭassistant to=functions.edit კომენტary  天天送json ճիշտ?{