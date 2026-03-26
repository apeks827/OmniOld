# Stage 4 Implementation Summary

**Date:** 2026-03-26  
**Scope:** Phase 9 Daily Orchestration Stage 4 - Grounded Daily Review Slice

## Goals Achieved

### 1. Ground `daily_explanation` in Real Evidence ✅

**Changes:**
- Updated `opti/domains/explanation/service.py`:
  - Modified `ExplanationService.__init__` to accept `task_repo` and `calendar_repo`
  - Rewrote `_gather_day_evidence` to query real data instead of placeholders
  - Updated `_analyze_deterministic` to use grounded evidence fields

**Evidence now includes:**
- `planned_tasks`: count of tasks created on the target day
- `completed_tasks`: count of completed tasks for the day
- `pending_tasks`: count of pending tasks for the day
- `calendar_event_count`: number of calendar events for the day
- `calendar_total_minutes`: total scheduled minutes from calendar
- `inbox_materialized_count`: from orchestration context (inbox_batch step)
- `scored_task_count`: from orchestration context (task_scoring step)

**Updated dependencies:**
- `opti/domains/orchestration/registry.py`: Pass `task_repo` and `calendar_repo` to `ExplanationService`
- `opti/api/deps.py`: Pass repositories to `ExplanationService` in dependency injection

### 2. Include Adaptive Suggestions in Materialized Review ✅

**Changes:**
- Updated `opti/domains/orchestration/registry.py`:
  - Modified `adaptive_suggestions_step_factory` to extract and return `proposal_summaries` (top 3)
  - Summaries include both adaptation candidate `proposed_change` and task candidate `text`

- Updated `opti/domains/orchestration/materialization.py`:
  - Modified `daily_review_materialization` to check for `adaptive_suggestions` in context
  - Appends "Proposals: ..." section to `summary_text` when proposals exist

**Result:**
Daily reviews now include actionable proposal text in their summary, making the materialized review more useful for human review.

### 3. Close Duration Persistence Contract ✅

**Finding:**
The `estimated_duration_minutes` persistence path was **already working correctly**:
- `TaskCandidate` model includes `estimated_duration_minutes` field
- `PlanExplanationService._persist_suggestions` extracts duration from LLM payload
- `TaskCandidateService.accept_and_materialize` passes duration to `TaskService.create_task`
- `TaskService.create_task` passes duration to `TaskRepository.create_task`
- `TaskRepository.create_task` persists duration to database

**No bug found.** The contract was already complete.

**Added explicit test coverage:**
- `test_task_candidate_duration_persistence`: Single candidate roundtrip
- `test_multiple_task_candidate_durations_roundtrip`: Multiple candidates with different durations

## Verification

Created `tests/integration/test_stage4_grounding.py` with 5 tests:

1. `test_daily_explanation_grounded_evidence`: Verifies real task and calendar counts
2. `test_daily_review_materialization_includes_adaptive_proposals`: Verifies proposals in summary
3. `test_task_candidate_duration_persistence`: Verifies duration roundtrip for single candidate
4. `test_multiple_task_candidate_durations_roundtrip`: Verifies duration roundtrip for multiple candidates
5. `test_daily_explanation_grounded_evidence_uses_orchestration_counts`: Verifies orchestration context integration

**Test Results:**
```
5 passed in 2.29s
```

## Files Modified

- `opti/domains/explanation/service.py` (129 lines changed)
- `opti/domains/orchestration/registry.py` (20 lines changed)
- `opti/domains/orchestration/materialization.py` (8 lines changed)
- `opti/api/deps.py` (4 lines changed)

## Files Added

- `tests/integration/test_stage4_grounding.py` (234 lines)

## Summary

Stage 4 successfully upgraded the daily orchestration pipeline to use grounded evidence instead of placeholders, included adaptive suggestion content in materialized reviews, and confirmed that the duration persistence contract was already working correctly. All changes are minimal, focused, and covered by automated tests.
