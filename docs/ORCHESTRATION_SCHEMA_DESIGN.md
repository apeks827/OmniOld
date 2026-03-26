# Orchestration Schema Design

This document defines the physical SQLite schema, locking strategy, and transaction boundaries for the Opti orchestration engine.

## 1. DDL (SQLite)

```sql
-- Container for a pipeline execution
CREATE TABLE orchestration_runs (
    run_id TEXT PRIMARY KEY,
    pipeline_type TEXT NOT NULL,         -- e.g., 'daily', 'weekly'
    scope_key TEXT NOT NULL,             -- e.g., 'day:2026-03-26'
    status TEXT NOT NULL,                -- 'pending', 'running', 'completed', 'failed', 'cancelled'
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    finished_at DATETIME,
    steps_total INTEGER DEFAULT 0,
    steps_completed INTEGER DEFAULT 0,
    steps_failed INTEGER DEFAULT 0,
    metadata_json TEXT                   -- Optional run-level context
);

-- Individual step status within a run
CREATE TABLE orchestration_steps (
    run_id TEXT NOT NULL,
    step_name TEXT NOT NULL,
    status TEXT NOT NULL,                -- 'pending', 'running', 'completed', 'failed', 'blocked', 'skipped'
    depends_on_json TEXT,                -- List of step_name dependencies
    idempotency_key TEXT,                -- Derived: scope_key + step_name
    output_summary_json TEXT,            -- Structured summary of step results
    started_at DATETIME,
    finished_at DATETIME,
    attempt_count INTEGER DEFAULT 0,
    PRIMARY KEY (run_id, step_name),
    FOREIGN KEY (run_id) REFERENCES orchestration_runs(run_id) ON DELETE CASCADE
);

-- Retry/failure history for each step
CREATE TABLE orchestration_step_attempts (
    attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    step_name TEXT NOT NULL,
    attempt_number INTEGER NOT NULL,
    status TEXT NOT NULL,
    error_code TEXT,
    error_message TEXT,
    error_details_json TEXT,
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    finished_at DATETIME,
    FOREIGN KEY (run_id, step_name) REFERENCES orchestration_steps(run_id, step_name) ON DELETE CASCADE
);

-- Distributed locking for orchestration scopes
CREATE TABLE orchestration_scope_locks (
    scope_key TEXT PRIMARY KEY,          -- e.g., 'day:2026-03-26'
    run_id TEXT NOT NULL,
    heartbeat_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL,        -- Hard expiry to clear zombie locks
    FOREIGN KEY (run_id) REFERENCES orchestration_runs(run_id)
);
```

## 2. Index Strategy

- **`orchestration_runs(scope_key, status)`**: For checking if a run already exists for a given scope.
- **`orchestration_steps(run_id, status)`**: For the engine to find the next available steps to execute.
- **`orchestration_step_attempts(run_id, step_name)`**: For retrieving failure history for a specific step.

## 3. Locking Protocol (Atomic Scope Locking)

To prevent concurrent runs for the same scope (e.g., two processes triggering "daily:2026-03-26"):

1. **Acquire Lock**: Use `INSERT INTO orchestration_scope_locks` with a unique `scope_key`.
   - SQLite `INSERT` is atomic. If the key exists, it fails with a constraint violation.
   - **Zombie Lock Recovery**: If `INSERT` fails, check if `expires_at < CURRENT_TIMESTAMP`. If expired, `DELETE` the old lock and retry `INSERT`.
2. **Heartbeat**: The engine must update `heartbeat_at` and `expires_at` periodically during long-running steps.
3. **Release Lock**: `DELETE FROM orchestration_scope_locks WHERE scope_key = ? AND run_id = ?` upon completion or fatal failure.

## 4. Transaction Safety & Boundaries

- **The Engine Loop**: Should NOT run in one big transaction. SQLite will lock the entire DB, blocking other app features.
- **Step Boundary**: Each step must run in its own transaction:
  1. Update `orchestration_steps.status` to 'running' + log `orchestration_step_attempts`. (Commit)
  2. Execute domain logic (e.g., `planner_service.run()`). (Commit within the domain service)
  3. Update `orchestration_steps.status` to 'completed'/'failed' + update `orchestration_runs` counters. (Commit)
- **Engine State**: Use `IMMEDIATE` transactions for status updates to avoid `SQLITE_BUSY` deadlocks when multiple workers check for "pending" steps.

## 5. Idempotency Recommendations

Steps must be safely re-runnable (Resume capability).

- **Check-Before-Work**: Each step implementation starts by checking if its work is already done for the `idempotency_key`.
- **Side-Effect Ordering**:
  - Perform DB changes first in a local transaction.
  - Perform external side-effects (e.g., sending Telegram notifications) last.
  - If a step fails after the DB change but before the notification, the next "Resume" attempt will see the DB work is done (via `idempotency_key`) and only retry the notification.
- **Stable Keys**: `idempotency_key` = `{scope_key}:{step_name}` ensures that even across different `run_id`s (retries), the system knows the logical work unit.
