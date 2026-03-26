# Stage 6: Frontend Visibility & Status Design

## Purpose

Stage 6 should make daily orchestration operationally visible from the product UI.

The goal is not to build a planner, scheduler console, or full observability stack. The goal is to give the operator a calm, bounded surface that answers:

- Did the last daily orchestration run complete?
- What happened in the last few runs?
- Which step failed, completed, is still running, or was blocked?
- What did each step actually do, in product language rather than raw JSON?

---

## Grounded Current Reality

This design is based on the code currently present in the repo, not the larger aspirational Phase 9 pipeline doc.

### Current implemented pipeline
The current `DAILY_PIPELINE` is a 5-step pipeline:

1. `inbox_batch`
2. `task_scoring`
3. `daily_explanation`
4. `adaptive_suggestions`
5. `daily_review_materialization`

### Current persisted state
The backend already persists:

- `orchestration_runs`
- `orchestration_steps`
- `orchestration_step_attempts`
- `orchestration_scope_locks`

This is enough to ship Stage 6 without adding new tables.

### Current limitations that matter for Stage 6

1. There is no orchestration HTTP API yet.
2. There is no frontend store or UI for orchestration state.
3. The current service does **not** fully materialize `blocked` step state in a UI-friendly way.
4. Step summaries exist as `output_summary_json`, but those are backend-shaped payloads, not operator-facing UI summaries.
5. Stage 5 scheduling is systemd-based, so the first UI should expose **app-visible run history**, not pretend it fully knows live systemd state.

---

## Product Surface Recommendation

## Primary placement
Add a new **"Daily Orchestration"** section inside **Settings**.

Why Settings first:
- matches current app information architecture;
- avoids adding a whole new top-level nav item too early;
- keeps this as an operator surface, not a main daily workflow screen;
- can ship incrementally with minimal routing churn.

## UI structure

### 1. Status card
Top card summarizing the latest known run:
- status badge: `completed`, `failed`, `running`, `pending`
- scope/date
- started time / finished time
- duration
- step progress (`4/5 completed`)
- short status line:
  - "Completed successfully"
  - "Failed in adaptive suggestions"
  - "Running: daily explanation"
  - "Pending / queued"

### 2. Recent run history list
A bounded list/table of recent runs, default 10–20 items.

Columns:
- date / scope
- status
- started
- duration
- completed/total
- failure hint (if failed)

Selecting a run opens a detail panel below or in a drawer.

### 3. Run detail panel
For the selected run, show the full pipeline in deterministic order.

Per step:
- step label
- state badge
- timing
- summary line
- expandable error details when failed
- expandable attempts when retries exist

This should look like a product status timeline / checklist, not a database browser.

### 4. Optional manual action row
Secondary controls only:
- `Refresh`
- optional `Run now`

Manual trigger is useful for testing/operator recovery, but should remain secondary to observability.

---

## UX Behavior

## Latest run card states

### Completed
- green badge
- clear success copy
- show duration and completed steps

### Failed
- red badge
- show failing step and short error summary
- CTA: view details
- optional secondary CTA later: retry

### Running
- blue badge
- show current active step if derivable
- show elapsed time
- allow refresh

### No runs yet
- neutral empty state
- copy like: "No orchestration runs recorded yet. The daily pipeline is scheduled externally and will appear here after the first app-visible run."

## Step presentation
Use friendly labels instead of raw step names:
- Inbox batch
- Task scoring
- Daily explanation
- Adaptive suggestions
- Daily review materialization

Each step row should show:
- status badge
- start/end time or elapsed duration
- one human summary line
- raw details only behind disclosure/expand

---

## API Design

The API should serve a UI-ready operator surface, not dump database rows directly.

## 1. Latest status summary
`GET /api/v1/orchestration/status`

Purpose:
- populate the top status card;
- give a lightweight snapshot for page load.

### Response shape
```json
{
  "pipeline": {
    "key": "daily_orchestration",
    "label": "Daily orchestration"
  },
  "schedule": {
    "mode": "systemd_timer",
    "nominal_local_time": "06:00",
    "visibility": "nominal_only"
  },
  "latest_run": {
    "run_id": "b9c2...",
    "scope_key": "day:2026-03-26",
    "scope_date": "2026-03-26",
    "status": "failed",
    "started_at": "2026-03-26T06:00:01Z",
    "finished_at": "2026-03-26T06:00:32Z",
    "duration_seconds": 31,
    "steps_total": 5,
    "steps_completed": 3,
    "steps_failed": 1,
    "steps_blocked": 1,
    "active_step": null,
    "failure_summary": {
      "step_name": "adaptive_suggestions",
      "step_label": "Adaptive suggestions",
      "error_code": "step_execution_error",
      "error_message": "..."
    },
    "status_summary": "Failed in Adaptive suggestions"
  }
}
```

Notes:
- `schedule.nominal_local_time` is intentionally static/product-visible, not a claim that the app has live timer introspection.
- `steps_blocked` is included because blocked downstream work is important operator information.

## 2. Recent run history
`GET /api/v1/orchestration/runs?limit=20&offset=0`

Purpose:
- populate recent history table/list.

### Response shape
```json
{
  "runs": [
    {
      "run_id": "b9c2...",
      "scope_key": "day:2026-03-26",
      "scope_date": "2026-03-26",
      "status": "completed",
      "started_at": "2026-03-26T06:00:01Z",
      "finished_at": "2026-03-26T06:01:10Z",
      "duration_seconds": 69,
      "steps_total": 5,
      "steps_completed": 5,
      "steps_failed": 0,
      "steps_blocked": 0,
      "status_summary": "Completed successfully"
    }
  ],
  "total": 14,
  "limit": 20,
  "offset": 0
}
```

Keep filters minimal for Stage 6:
- `limit`
- `offset`
- optional `status`

No advanced analytics or wide filtering yet.

## 3. Run detail
`GET /api/v1/orchestration/runs/{run_id}`

Purpose:
- populate step-by-step inspection view.

### Response shape
```json
{
  "run": {
    "run_id": "b9c2...",
    "scope_key": "day:2026-03-26",
    "scope_date": "2026-03-26",
    "status": "failed",
    "started_at": "2026-03-26T06:00:01Z",
    "finished_at": "2026-03-26T06:00:32Z",
    "duration_seconds": 31,
    "steps_total": 5,
    "steps_completed": 3,
    "steps_failed": 1,
    "steps_blocked": 1,
    "trigger": {
      "source": "cli"
    }
  },
  "steps": [
    {
      "step_name": "inbox_batch",
      "step_label": "Inbox batch",
      "sequence": 1,
      "status": "completed",
      "depends_on": [],
      "started_at": "2026-03-26T06:00:01Z",
      "finished_at": "2026-03-26T06:00:05Z",
      "duration_seconds": 4,
      "summary": {
        "headline": "Processed 3 inbox items",
        "metrics": [
          { "key": "processed", "label": "Processed", "value": 3 },
          { "key": "failed", "label": "Failed", "value": 0 },
          { "key": "skipped", "label": "Skipped", "value": 12 }
        ],
        "raw": {
          "processed_count": 3,
          "failed_count": 0,
          "skipped_count": 12
        }
      },
      "attempts": [
        {
          "attempt_number": 1,
          "status": "completed",
          "started_at": "2026-03-26T06:00:01Z",
          "finished_at": "2026-03-26T06:00:05Z",
          "error_code": null,
          "error_message": null
        }
      ]
    }
  ]
}
```

Important: `summary.headline` and `summary.metrics` should be API-prepared, not left for frontend guesswork.

## 4. Optional manual trigger
`POST /api/v1/orchestration/runs`

### Request
```json
{
  "scope_date": "2026-03-26",
  "trigger_source": "manual"
}
```

### Response
```json
{
  "accepted": true,
  "run": {
    "run_id": "b9c2...",
    "scope_key": "day:2026-03-26",
    "status": "running"
  }
}
```

Notes:
- This should be optional for Stage 6 MVP.
- If implemented, it must create/use a **fresh DB lifecycle**, not reuse a request-scoped connection after response.
- Primary goal remains visibility, not trigger management.

---

## Minimal Backend Changes

## No new tables required
The current schema is enough.

## Required backend additions

### 1. New orchestration API router
Add `opti/api/v1/orchestration.py` and register it in `opti/api/router.py`.

### 2. Repository query methods
Add read-focused repository methods for:
- latest run;
- paginated recent runs;
- run details;
- step attempts;
- latest failed step / active step derivation helpers if useful.

### 3. UI serializer/presenter layer
Do **not** send raw DB models directly.
Add API-level serializers that:
- parse `depends_on_json`;
- parse `metadata_json`;
- parse `output_summary_json`;
- compute `duration_seconds`;
- map internal step names to labels;
- generate `status_summary` / `failure_summary`;
- convert backend step output into stable UI summary blocks.

### 4. Materialize blocked state explicitly
This is the one meaningful behavior gap for Stage 6.

Current issue:
- when a step fails, dependent steps are not clearly persisted as `blocked` for the UI.

Recommended minimal fix:
- when a run ends with unresolved remaining steps due to upstream failure, mark those remaining steps as `blocked` before finalizing the run.

This is more important than adding fancy metadata because the UI needs to distinguish:
- not started yet;
- running now;
- failed;
- blocked by previous failure.

## Optional backend addition
If a clean failure summary is hard to derive from attempts each time, add **read-time derivation first**, not schema columns.
Do not add redundant run-level error columns in Stage 6 unless the query path proves awkward.

---

## Summary Presentation Rules

The UI should receive normalized summaries for known steps.

### Example mappings

#### `inbox_batch`
Headline:
- "Processed 3 inbox items"

Metrics:
- processed
- failed
- skipped

#### `task_scoring`
Headline:
- "Scored 42 pending tasks"

Metrics:
- scored count
- top score if useful

#### `daily_explanation`
Headline:
- use narrative summary if present

Metrics:
- bottleneck

#### `adaptive_suggestions`
Headline:
- "Generated 2 adaptation suggestions and 1 task suggestion"

Metrics:
- adaptation candidates
- task candidates

#### `daily_review_materialization`
Headline:
- "Updated daily review"

Metrics:
- review id (hidden or secondary)
- created new vs updated existing

Rule: the frontend may show expandable raw JSON for debugging later, but the primary surface must use normalized summaries.

---

## Frontend Design

## New frontend pieces

### Types
Create `src/types/orchestration.ts` for:
- run summary;
- run detail;
- step detail;
- step attempt;
- status enums;
- trigger request/response if manual action ships now.

### API client
Create `src/api/orchestration.ts`.

### Store
Create `src/stores/orchestration.ts` with:
- `latestStatus`
- `runs`
- `selectedRun`
- loading/error state
- `fetchStatus()`
- `fetchRuns()`
- `fetchRun(runId)`
- optional `triggerRun()`

### Settings UI section
Add a new section beneath existing settings blocks:
- latest status card;
- recent runs list/table;
- selected run detail block;
- refresh control;
- optional run-now button.

## Interaction model
- Load latest status and recent runs on Settings page mount.
- Default to latest run selected.
- Refresh is manual for Stage 6.
- No auto-poll loop by default.
- If a manual run is started, frontend may perform light bounded refresh (for example once immediately and once after a short delay), but do not build a real-time dashboard.

---

## Explicit Out of Scope

Stage 6 should **not** include:

- full systemd/journal introspection in the UI;
- next-fire-time sourced from live systemd state;
- SSE/websocket real-time execution streaming;
- DAG editor / planner / orchestration designer;
- cross-pipeline management beyond current daily orchestration;
- bulk retry/cancel controls;
- arbitrary raw DB/admin browser surfaces;
- generalized observability framework.

---

## Developer Execution Plan

A developer can execute Stage 6 in this order:

1. **Backend read API**
   - add orchestration router;
   - add repository read methods;
   - implement response serializers.

2. **Blocked-state fix**
   - ensure unresolved downstream steps become `blocked` when upstream failure prevents execution.

3. **Frontend foundation**
   - add orchestration types, API client, store.

4. **Settings surface**
   - add latest status card;
   - add recent runs list;
   - add run detail panel.

5. **Optional manual trigger**
   - add only if time remains after visibility surface is working.

6. **QA focus**
   - successful run renders clearly;
   - failed run shows failing step and blocked downstream steps;
   - no-runs empty state is clean;
   - step summaries are human-readable;
   - refresh works without page instability.

---

## Final Recommendation

Ship Stage 6 as a **Settings-based operator surface** backed by a small orchestration read API.

Keep it narrow:
- one latest-status endpoint;
- one recent-runs endpoint;
- one run-detail endpoint;
- optional manual-trigger endpoint.

Do not add new tables.
Do add explicit blocked-step materialization and UI-ready summary serialization.

That gives Opti a product-grade observability surface for daily orchestration without drifting into admin-panel sprawl or fake systemd awareness.