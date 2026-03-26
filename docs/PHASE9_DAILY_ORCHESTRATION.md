# PHASE 9: Daily Orchestration

_Status: Complete — Stage 1, Stage 2, Stage 3, Stage 4, Stage 5, and Stage 9 completed_

> See `STAGE3_CONTEXT_COUPLING_IMPLEMENTATION.md` for the Stage 3 context coupling implementation.
> See `STAGE4_GROUNDED_DAILY_REVIEW_IMPLEMENTATION.md` for the Stage 4 grounded daily review implementation.
> See `STAGE5_SCHEDULING_AUTOMATION_IMPLEMENTATION.md` for the Stage 5 scheduling automation implementation.

**Purpose**: To automate the daily workflow of Opti, creating a seamless rhythm of morning planning, midday adaptation, and evening reflection. This phase transforms Opti from a reactive tool into a proactive daily companion with comprehensive observability and error handling.

This plan is grounded in the principles of `ORCHESTRATION.md` and focuses on creating a deterministic, auditable, resumable, and observable daily execution pipeline.

---

## 1. Core Problem

Currently, Opti requires manual triggering of various daily operations:
- Morning planning review
- Midday replanning when reality diverges from the plan
- Evening review and habit evaluation
- Notification digest generation

This manual orchestration creates friction and reduces the system's value as a proactive assistant. The user must remember to trigger these operations, and there's no guarantee they happen in the correct order or handle failures gracefully.

## 2. Product Vision

### Core Intent
Build a **Daily Orchestration Pipeline** that automatically coordinates the daily workflow, handles dependencies correctly, provides clear visibility into execution state, and enables manual intervention when needed.

### User Experience Goal
1. **Morning (8:00 AM)**: User receives a morning brief with today's plan, habit context, and adaptive suggestions.
2. **Midday (1:00 PM)**: If execution has drifted significantly, the system automatically replans and notifies the user.
3. **Evening (8:00 PM)**: User receives an evening review with execution analysis, habit evaluation, and preparation for tomorrow.
4. **Continuous**: The system handles failures gracefully, can resume from interruptions, maintains an audit trail, and provides operator visibility into run history and statistics.

### Architectural Principles
1.  **Deterministic Execution Order**: Steps execute in a defined dependency graph.
2.  **Idempotent Operations**: Each step can be safely retried without side effects.
3.  **Graceful Degradation**: Failures in non-critical steps don't block the entire pipeline.
4.  **Auditable State**: Every run is persisted with step-level status and error details.
5.  **Resumable**: Failed runs can be resumed without re-executing successful steps.
6.  **Observable**: Run history, statistics, and manual retry capabilities are available via API and UI.
7.  **Error-Centric**: All errors across frontend, backend, and orchestration are captured in unified storage with correlation IDs.

---

## 3. Daily Pipeline Architecture

### Execution Order

```
1. inbox_batch              (ingest new items)
2. task_materialization     (convert inbox → tasks)
3. health_sync              (update health data)
4. energy_evaluation        (compute energy state)
5. scenario_detection       (detect overload/recovery)
6. planner_inputs_refresh   (prepare planner context)
7. habit_evaluation         (process yesterday's habits)
8. daily_review_generation  (analyze yesterday)
9. planner_run              (generate today's plan)
10. morning_brief_build     (prepare morning notification)
11. midday_check            (optional: trigger replan if needed)
12. evening_review_build    (prepare evening notification)
13. notification_digest     (consolidate notifications)
14. outbox_preparation      (prepare for delivery)
```

### Dependency Graph

```
task_materialization ← inbox_batch
energy_evaluation ← health_sync
scenario_detection ← energy_evaluation
planner_inputs_refresh ← scenario_detection
daily_review_generation ← habit_evaluation, scenario_detection
planner_run ← planner_inputs_refresh
morning_brief_build ← planner_run, daily_review_generation
notification_digest ← morning_brief_build, evening_review_build
outbox_preparation ← notification_digest
```

---

## 4. Staged Implementation

### Stage 0: Design & Contracts

**Goal**: Define the orchestration schema, step contracts, and failure handling policies.

**Deliverables**:
-   Orchestration run schema and step status enums.
-   Dependency graph definition.
-   Retry and resume policies.
-   Locking mechanism to prevent concurrent runs.

### Stage 1: Backend - Orchestration Foundation [COMPLETED]

**Goal**: Implement the core orchestration engine and persistence layer.

**Deliverables**:
-   New tables:
    -   `orchestration_runs`
    -   `orchestration_steps`
    -   `orchestration_step_attempts`
    -   `orchestration_scope_locks`
-   `OrchestrationService` that can execute a pipeline definition.
-   Step execution framework with status tracking and error capture.
-   Unit tests for orchestration logic.

### Stage 2: Backend - Daily Pipeline Definition [COMPLETED]

**Goal**: Define and implement the daily pipeline with all required steps.
**Current Status**: See [STAGE2_DAILY_PIPELINE_STATUS.md](./STAGE2_DAILY_PIPELINE_STATUS.md) for actual maturity.

**Deliverables**:
-   Daily pipeline configuration with step order and dependencies.
-   Integration of existing services (inbox, tasks, planner, habits, review) as orchestration steps.
-   Idempotency keys for each step.
-   Integration tests for the full daily pipeline.

### Stage 3: Backend - Context Coupling & Daily Review Materialization [COMPLETED]

**Goal**: Turn isolated orchestration steps into a connected daily pipeline with shared context and a persisted daily review artifact.

**Current Status**: See [STAGE3_CONTEXT_COUPLING_IMPLEMENTATION.md](./STAGE3_CONTEXT_COUPLING_IMPLEMENTATION.md) for the shipped implementation.

**Delivered**:
-   Shared execution context built from completed step outputs.
-   Explicit `depends_on` wiring in the daily pipeline definition.
-   New `daily_review_materialization` step that creates/updates `daily_reviews` from orchestration context.
-   End-to-end bottleneck taxonomy alignment, including `admin_leakage`.
-   Integration coverage for bottleneck preservation and fallback behavior.

**Known Debt (resolved in Stage 4)**:
-   Stage 3 originally shipped without adaptive suggestion content embedded in `daily_reviews.summary_text`.
-   That gap is closed in Stage 4, where proposal summaries are folded into the materialized review narrative.

### Stage 4: Backend - Grounded Daily Review Implementation [COMPLETED]

**Goal**: Transition daily explanations from heuristic placeholders to grounded, reality-based evidence while including adaptive suggestion summaries in materialized reviews.

**Deliverables**:
-   Real task and calendar data used in `daily_explanation` instead of placeholders.
-   Adaptive suggestion summaries embedded in `daily_reviews.summary_text`.
-   Duration persistence contract verified from candidate generation to task materialization.
-   Honest documentation framing grounded explanations as directional/product-useful analysis, not perfect forecasting.

**Status**: See [STAGE4_GROUNDED_DAILY_REVIEW_IMPLEMENTATION.md](./STAGE4_GROUNDED_DAILY_REVIEW_IMPLEMENTATION.md) for detailed implementation notes.

### Stage 5: Scheduling Automation [COMPLETED]

**Goal**: Add automatic daily execution for the orchestration pipeline using user-level systemd scheduling.

**Delivered**:
-   User-level `systemd` service for daily orchestration execution.
-   User-level `systemd` timer configured for **06:00 local time**.
-   `Persistent=true` catch-up behavior for missed scheduled runs.
-   Shell wrapper script to prepare environment, invoke the orchestration CLI, and persist file logs.

**Status**: See [STAGE5_SCHEDULING_AUTOMATION_IMPLEMENTATION.md](./STAGE5_SCHEDULING_AUTOMATION_IMPLEMENTATION.md) for implementation details.

**Known MVP Debt** (Resolved in Stage 9):
-   First-class observability remained incomplete.
-   Timer state and orchestration health were too hidden in systemd/journal/logs.
-   The next priority was UI-visible orchestration status.

### Stage 6: Frontend - Orchestration Visibility [COMPLETED]

**Goal**: Provide UI visibility into orchestration status and history.

**Deliverables**:
-   Settings or Admin page showing recent orchestration runs.
-   Step-level status display with error details.
-   Manual trigger buttons for testing.
-   Retry and resume actions for failed runs.

### Stage 9: Orchestration Observability and Unified Error Storage [COMPLETED]

**Goal**: Enhance orchestration with comprehensive observability (history, filters, pagination, statistics, manual retry) and unified error storage with correlation support.

**Delivered**:
- **Orchestration Observability:**
  - Enhanced `/api/v1/orchestration/runs` with status/date filters and pagination
  - New `/api/v1/orchestration/runs/stats` for aggregated success/failure metrics
  - New `/api/v1/orchestration/runs/{run_id}/retry` for manual retry capability
  - Frontend UI with statistics panel, filters, pagination, and retry buttons
  - Manual retry creates new independent run (does not resume original run)
  - Improved failure visibility with error summaries and status indicators

- **Unified Error Storage:**
  - Centralized `error_events` table for frontend, backend, and orchestration errors
  - API endpoints: `/api/v1/errors/frontend`, `/api/v1/errors`, `/api/v1/errors/stats`, `/api/v1/errors/correlation/{id}`
  - Frontend ErrorReporter service with batching and correlation ID tracking
  - Backend error handlers that persist errors to unified storage
  - Orchestration step failures mirrored to unified storage with correlation IDs
  - Cross-layer error correlation via shared correlation IDs
  - Error statistics and aggregation capabilities

**Status**: See:
- `docs/STAGE9_OBSERVABILITY_ARCHITECTURE.md` - orchestration observability architecture
- `docs/STAGE9_OBSERVABILITY_API.md` - orchestration observability API reference
- `docs/UNIFIED_ERROR_STORAGE_ARCHITECTURE.md` - unified error storage architecture
- `docs/ERROR_STORAGE_API.md` - unified error storage API reference
- `docs/STAGE9_QA_REPORT.md` - QA verification for observability
- `docs/UNIFIED_ERROR_STORAGE_QA_VERIFICATION_REPORT.md` - QA verification for error storage

---

## 5. Contracts & Schemas

### Orchestration Run Schema
```json
{
  "run_id": "orch_20260325_daily",
  "pipeline_type": "daily",
  "scope_key": "day:2026-03-25",
  "status": "completed",
  "started_at": "2026-03-25T05:00:00Z",
  "finished_at": "2026-03-25T05:02:34Z",
  "steps_total": 14,
  "steps_completed": 14,
  "steps_failed": 0,
  "steps_blocked": 0
}
```

### Orchestration Run Summary Schema (Stage 9 Enhancement)
```json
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
```

### Orchestration Run Statistics Schema (Stage 9 Enhancement)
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

### Error Event Schema (Unified Error Storage)
```json
{
  "id": "05e7c36f-77b9-4aba-b1f1-b92e1eb2d9cc",
  "timestamp": "2026-03-27T00:02:51.418971",
  "level": "WARNING",
  "source": "backend",
  "error_type": "not_found",
  "message": "Task not found",
  "context": {
    "path": "/api/v1/tasks/nonexistent-id",
    "method": "GET",
    "query_params": {"id": "nonexistent-id"}
  },
  "stack_trace": null,
  "correlation_id": "b1f42626-7a87-44d4-8fc6-4c70b97374de",
  "user_id": null,
  "session_id": null,
  "created_at": "2026-03-27T00:02:51.418971"
}
```

### Orchestration Step Schema
```json
{
  "run_id": "orch_20260325_daily",
  "step_name": "planner_run",
  "phase": "compute",
  "status": "completed",
  "depends_on": ["planner_inputs_refresh"],
  "idempotency_key": "day:2026-03-25:planner_run",
  "attempt_count": 1,
  "output_summary": {
    "tasks_scheduled": 8,
    "blocks_created": 5
  }
}
```

### Failure Envelope Schema
```json
{
  "code": "database_locked",
  "failure_class": "infra_failure",
  "message": "Database is locked",
  "retryable": true,
  "details": {
    "step": "task_materialization",
    "timestamp": "2026-03-25T05:01:23Z"
  }
}
```

---

## 6. Notification Integration

### Morning Brief Content
-   Today's plan summary
-   Habit context (current streaks, simplify/reward mode)
-   Adaptive suggestions from yesterday's review
-   Energy and scenario context

### Midday Replan Notification
-   Triggered only if significant drift detected
-   Summary of what changed
-   Explanation of why replan was needed
-   Updated plan for the afternoon

### Evening Review Content
-   Execution analysis (what was completed, what wasn't)
-   Habit evaluation results
-   Streak updates
-   Adaptive suggestions for tomorrow
-   Weekly progress context (if applicable)

---

## 7. Testing Requirements

### Unit Tests
-   Orchestration step execution and status tracking.
-   Dependency resolution logic.
-   Failure classification and retry eligibility.
-   Idempotency key generation and validation.
-   Stage 9 observability components (pagination, filtering, statistics).
-   Error event capture and correlation.

### Integration Tests
-   Full daily pipeline execution with all steps.
-   Failure in one step correctly blocks dependent steps.
-   Resume after failure skips successful steps.
-   Retry of a failed step creates a new run correctly.
-   Concurrent run prevention via scope locks.
-   Stage 9 API endpoints (history, stats, retry).
-   Error storage API endpoints and correlation flow.

### End-to-End Tests
-   Scheduled daily run completes successfully.
-   Morning brief is generated and delivered.
-   Evening review is generated and delivered.
-   Manual trigger via CLI works correctly.
-   Orchestration failures are visible in UI with error details.
-   Manual retry works and creates new independent run.
-   Errors from all layers (frontend, backend, orchestration) are captured in unified storage.

---

## 8. Success Criteria

-   Daily orchestration runs automatically at scheduled times.
-   All steps execute in the correct dependency order.
-   Failures are handled gracefully with clear error messages.
-   Failed runs can be resumed without re-executing successful steps.
-   Users receive timely morning briefs and evening reviews.
-   The system maintains a complete audit trail of all orchestration runs.
-   Manual intervention is only required for exceptional cases.
-   Existing task, calendar, and habit functionality remains unaffected.
-   **Stage 9 Enhancements:**
  - Historical run visibility is available with filtering and pagination.
  - Aggregated run statistics are available for trend analysis.
  - Failed runs can be manually retried from UI/API.
  - Manual retry creates new independent run preserving original.
  - All errors from frontend, backend, and orchestration are captured in unified storage.
  - Cross-layer error correlation is possible via correlation IDs.
  - Error statistics and analysis are available via API.

