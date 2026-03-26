-- Migration: Orchestration Engine Schema
-- Phase 9 Daily Orchestration Stage 1: Backend Foundation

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
    expires_at DATETIME NOT NULL         -- Hard expiry to clear zombie locks
);

-- Indexes for performance
CREATE INDEX idx_orchestration_runs_scope_status ON orchestration_runs(scope_key, status);
CREATE INDEX idx_orchestration_steps_run_status ON orchestration_steps(run_id, status);
CREATE INDEX idx_orchestration_step_attempts_run_step ON orchestration_step_attempts(run_id, step_name);
