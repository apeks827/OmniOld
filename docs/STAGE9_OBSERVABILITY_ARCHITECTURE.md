# Stage 9 Observability Architecture

**Last Updated:** 2026-03-27  
**Status:** Implemented and QA-verified

This document describes the architecture added in Stage 9 for orchestration observability.

---

## 1. Purpose

Stage 9 adds an observability layer on top of the existing daily orchestration system so that operators can:

- inspect historical runs rather than only the latest status;
- filter runs by status and date range;
- paginate through larger histories safely;
- see aggregated run statistics over recent periods;
- retry failed or cancelled runs from the UI;
- understand failure location and summary without digging into raw tables.

This layer is intentionally additive. It does not replace the orchestration execution engine or the source-of-truth orchestration tables.

---

## 2. Architectural Position

```text
systemd timer / manual trigger / retry action
                |
                v
      OrchestrationService.execute_pipeline()
                |
                v
    orchestration_runs / orchestration_steps /
      orchestration_step_attempts tables
                |
                v
    presenter layer (UI-ready run summaries)
                |
                v
  orchestration API endpoints (/status, /runs, /runs/stats,
            /runs/{id}, /runs/{id}/retry)
                |
                v
        Pinia store + orchestration UI section
```

Stage 9 sits between raw orchestration persistence and operator-facing UI/API responses.

---

## 3. Main Components

### 3.1 Repository Layer

**File:** `opti/domains/orchestration/repository.py`

Responsibilities:
- query orchestration runs with pagination;
- apply status and date filters;
- aggregate run-level statistics for a lookback window;
- continue serving run detail data and step attempts.

Key additions:
- `list_runs(..., from_date, to_date)`
- `get_run_stats(days_back, pipeline_type)`

This layer stays close to SQLite and remains the source of operational truth for Stage 9 metrics.

### 3.2 Service Layer

**File:** `opti/domains/orchestration/service.py`

Responsibilities:
- execute orchestration pipelines;
- enforce scope locking;
- create new retry runs;
- mirror orchestration step failures into unified error storage.

Key addition:
- `retry_failed_run(run_id, pipeline_def)`

Important semantics:
- retry is implemented by calling `execute_pipeline(..., force_new_run=True)`;
- this bypasses resume behavior for active/failed runs;
- original failed or cancelled run remains unchanged.

### 3.3 Presenter Layer

**File:** `opti/domains/orchestration/presenters.py`

Responsibilities:
- convert raw run/step/attempt records into UI-ready summaries;
- calculate derived fields like duration, success rate, blocked step count;
- expose failure summaries and human-readable status summaries;
- derive retry metadata and trigger source for display.

Key additions:
- `OrchestrationRunSummary.step_count`
- `OrchestrationRunSummary.success_rate`
- `OrchestrationRunSummary.is_manual_retry`
- `OrchestrationRunSummary.trigger_source`
- `OrchestrationRunSummary.error_summary`
- `OrchestrationRunStatsResponse`

### 3.4 API Layer

**File:** `opti/api/v1/orchestration.py`

Responsibilities:
- expose filtered run history;
- expose aggregated stats;
- expose retry action as explicit API contract.

Key endpoints:
- `GET /api/v1/orchestration/runs`
- `GET /api/v1/orchestration/runs/stats`
- `POST /api/v1/orchestration/runs/{run_id}/retry`

### 3.5 Frontend Layer

**Files:**
- `opti-frontend/src/api/orchestration.ts`
- `opti-frontend/src/stores/orchestration.ts`
- `opti-frontend/src/features/orchestration/OrchestrationSection.vue`

Responsibilities:
- fetch filtered/paginated history;
- fetch stats panel data;
- submit retry actions;
- preserve filter state across pagination and refresh;
- render retry badges, status summaries, and failure summaries.

---

## 4. Data Model Usage

Stage 9 reuses existing orchestration tables.

### 4.1 Source Tables

- `orchestration_runs`
- `orchestration_steps`
- `orchestration_step_attempts`
- `orchestration_scope_locks`

### 4.2 No New Stage 9 Tables

Stage 9 intentionally avoids creating a separate observability table.

Instead, it derives the observability view from:
- run state and timing in `orchestration_runs`;
- step state in `orchestration_steps`;
- failure detail in `orchestration_step_attempts`;
- retry/trigger metadata in `metadata_json`.

This keeps the implementation SQLite-first and avoids duplicate state.

---

## 5. Run History Flow

```text
UI opens orchestration section
    -> store.fetchRuns(limit, offset, status, start_date, end_date)
    -> GET /api/v1/orchestration/runs
    -> presenter.present_run_list(...)
    -> repository.list_runs(...)
    -> repository.list_steps(run_id)
    -> repository.list_attempts_for_run(run_id)
    -> UI receives enriched run summaries
```

The presenter adds fields not stored directly in the database:
- `duration_seconds`
- `steps_blocked`
- `active_step`
- `failure_summary`
- `status_summary`
- `success_rate`
- `is_manual_retry`
- `trigger_source`
- `error_summary`

---

## 6. Statistics Flow

```text
UI loads stats panel
    -> store.fetchStats(daysBack)
    -> GET /api/v1/orchestration/runs/stats?days_back=7
    -> presenter.present_run_stats(...)
    -> repository.get_run_stats(days_back=7)
    -> SQLite aggregation over orchestration_runs and failed attempts
    -> UI receives total/success/failure/duration metrics
```

Returned statistics include:
- total runs;
- successful runs;
- failed runs;
- average duration;
- success rate percentage;
- failure reason counts.

---

## 7. Retry Flow

```text
Operator clicks Retry on failed run
    -> POST /api/v1/orchestration/runs/{run_id}/retry
    -> OrchestrationService.retry_failed_run(run_id, DAILY_PIPELINE)
    -> validate original status is failed/cancelled
    -> copy metadata and add retry markers
    -> execute_pipeline(..., force_new_run=True)
    -> create new run with new run_id
    -> return new_run_id to caller
    -> UI refreshes history and detail state
```

### Retry Guarantees

- retry creates a new run ID;
- retry does not mutate the old run into running/pending;
- retry does not reuse prior step execution state;
- retry still respects scope locking, so conflicting active execution is prevented.

This behavior was explicitly fixed before final documentation and verified in integration tests plus QA.

---

## 8. Scope Parsing and Invalid Scope Handling

A related fix in this slice hardens orchestration scope parsing.

### Problem
Previously, malformed or internal values such as `run` or `--help` could surface as raw scope-like display values in the UI for failed/manual test runs.

### Current Behavior
- valid day scopes like `day:2026-03-26` resolve to `scope_date = "2026-03-26"`;
- invalid values do not get treated as valid day scopes;
- frontend displays a localized invalid-scope label instead of leaking raw internal values.

This is both a correctness and operator-clarity improvement.

---

## 9. Failure Representation

Stage 9 improves operator visibility into failures by surfacing:

- latest failed step name;
- friendly step label;
- error code;
- error message;
- compact `error_summary` for history cards;
- detailed attempt-level failure data in run detail view.

### Why This Matters
Without Stage 9, a run might simply appear failed. With Stage 9, the operator can immediately see:
- where it failed;
- whether it is worth retrying;
- whether the failure pattern is repetitive.

---

## 10. Relationship to Unified Error Storage

Stage 9 observability and unified error storage are complementary:

- Stage 9 answers: *What happened in orchestration history?*
- Unified error storage answers: *What failed across the whole system, and how do failures correlate?*

When an orchestration step fails:
1. failure is stored in `orchestration_step_attempts`;
2. run status is updated in orchestration tables;
3. failure is mirrored into `error_events` with `source = orchestration` and `correlation_id = run_id`.

This means Stage 9 and unified error storage share a common observability story without collapsing into one table.

---

## 11. Frontend UX Model

The orchestration UI now has four distinct surfaces:

### 11.1 Status Card
Latest run summary for quick health visibility.

### 11.2 Statistics Panel
Aggregated recent health:
- total runs
- successful runs
- failed runs
- success rate
- average duration

### 11.3 Filtered History List
Operator can narrow by:
- status
- start date
- end date
- page

### 11.4 Run Detail
Operator can inspect:
- ordered steps
- per-step summaries
- attempts and errors
- failure reason
- trigger source

This creates a practical observability surface rather than raw admin-table exposure.

---

## 12. Verification Status

Stage 9 is considered complete for this commit because:

- backend endpoints are implemented;
- frontend UI is implemented;
- pagination and filters work;
- retry creates a new independent run;
- stats aggregation works;
- translation/polish regressions found during QA were fixed;
- targeted QA re-verification passed.

Primary verification documents:
- `docs/STAGE9_QA_REPORT.md`
- `STAGE9_IMPLEMENTATION_SUMMARY.md`
- `STAGE9_FIXES_SUMMARY.md`

---

## 13. Design Constraints and Tradeoffs

### Chosen Approach
- derive observability from existing orchestration tables;
- keep retry explicit and conservative;
- use presenters for UI-ready shaping;
- avoid introducing a separate analytics subsystem.

### Benefits
- minimal schema complexity;
- no duplicate orchestration state;
- low operational overhead;
- easy SQLite inspection;
- truthful operator model.

### Non-goals in this stage
- real-time streaming updates;
- alerting/notifications for failed runs;
- long-term trend dashboards;
- external observability backends.

---

## 14. Related Documents

- `docs/STAGE9_OBSERVABILITY_API.md`
- `docs/PHASE9_DAILY_ORCHESTRATION.md`
- `docs/STAGE9_QA_REPORT.md`
- `STAGE9_IMPLEMENTATION_SUMMARY.md`
- `STAGE9_FIXES_SUMMARY.md`
- `docs/UNIFIED_ERROR_STORAGE_ARCHITECTURE.md`

---

## 15. Truthful Status Statement

For this commit, the accurate framing is:

- **Stage 9 observability is functionally complete.**
- **Stage 9 observability is QA-verified.**
- **Manual retry creates a new independent run, not a resume.**
- **Scope parsing/display hardening for invalid orchestration scopes is included in this slice.**
- **Orchestration observability now connects cleanly to unified error storage via orchestration error mirroring.**
